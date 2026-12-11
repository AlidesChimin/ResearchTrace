"""Execução convencional e protegida de scripts científicos no ResearchTrace.

Garantias e limites:
1. Preserva cópia identificável e SHA-256 do script efetivamente executado e das
   entradas utilizadas, independentemente de alterações posteriores no original.
2. No modo protegido, executa fora do workspace do projeto (permissão 0700) via
   bubblewrap (--unshare-all --cap-drop ALL --clearenv), com suporte opcional
   somente leitura às bibliotecas do ambiente virtual (.venv/lib).
3. Diferencia isolamento solicitado, isolamento estabelecido, início da execução
   e falha de inicialização do sandbox, sem fallback silencioso.
4. Suprime saídas de terminal e metadados arbitrários no modo restritivo.
"""
from __future__ import annotations

import hashlib
import importlib.metadata
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

from .audit import SENSITIVE_VALUE_RE, sha256_file

TRACKED_LIBRARIES = ("openpyxl", "psycopg", "numpy", "pandas", "matplotlib")


@dataclass
class RunResult:
    returncode: int | None
    execution_status: str
    execution_phase: str
    stdout: str
    stderr: str
    run_id: str
    run_dir: str
    isolation: str
    isolation_requested: bool
    isolation_established: bool
    execution_started: bool
    initialization_failed: bool
    isolation_mechanism_version: str | None
    network_isolated: bool
    canary_check_status: str
    canary_detected: bool | None
    output_policy: str
    executed_script_sha256: str
    executed_instrument_ref: str
    inputs_sha256: list[dict[str, str]]
    python_version: str
    python_executable_resolved: str
    relevant_libraries: dict[str, str]
    stdout_bytes: int
    stderr_bytes: int
    stdout_lines: int
    stderr_lines: int
    stdout_sha256: str
    artifacts: list[dict[str, Any]] = field(default_factory=list)
    coverage_limitations: list[str] = field(default_factory=list)


def default_protected_runs_dir(project_root: Path | str) -> Path:
    """Retorna diretório protegido fora do workspace do agente (permissão 0700)."""
    resolved = str(Path(project_root).resolve())
    project_hash = hashlib.sha256(resolved.encode("utf-8")).hexdigest()[:12]
    base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    target = base / "researchtrace" / "protected_runs" / project_hash
    target.mkdir(parents=True, exist_ok=True)
    os.chmod(target, 0o700)
    return target


def load_local_canaries(project_root: Path | str) -> list[str]:
    """Carrega canários sintéticos registrados localmente em config/canaries.local.json."""
    canary_path = Path(project_root).resolve() / "config" / "canaries.local.json"
    if not canary_path.is_file():
        return []
    try:
        data = json.loads(canary_path.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return [str(t) for t in data if isinstance(t, str) and t.strip()]
    except Exception:
        pass
    return []


def merge_canary_tokens(project_root: Path | str, explicit: Iterable[str] = ()) -> list[str]:
    """Combina canários locais registrados com canários explicitamente informados."""
    merged: list[str] = []
    for token in [*load_local_canaries(project_root), *explicit]:
        if isinstance(token, str) and token.strip() and token not in merged:
            merged.append(token)
    return merged


def _display_run_dir(run_dir: Path, project_root: Path, *, protected: bool) -> str:
    if protected:
        return f"protected://{run_dir.name}"
    try:
        return run_dir.resolve().relative_to(project_root.resolve()).as_posix()
    except ValueError:
        return run_dir.name


def _redact(text: str, tokens: Iterable[str]) -> str:
    output = SENSITIVE_VALUE_RE.sub("[REDACTED]", text)
    for token in tokens:
        if token:
            output = output.replace(token, "[REDACTED_CANARY]")
    return output


def _collect_library_versions() -> dict[str, str]:
    versions: dict[str, str] = {}
    for pkg in TRACKED_LIBRARIES:
        try:
            versions[pkg] = importlib.metadata.version(pkg)
        except importlib.metadata.PackageNotFoundError:
            continue
    return versions


def _bwrap_version(bwrap_path: str) -> str | None:
    try:
        proc = subprocess.run([bwrap_path, "--version"], capture_output=True, text=True, timeout=5, check=False)
        return proc.stdout.strip() or None
    except Exception:
        return None


def _bwrap_command(run_dir: Path, runner_wrapper_name: str, python_bin: Path) -> tuple[list[str] | None, str | None]:
    bwrap = shutil.which("bwrap")
    if not bwrap:
        return None, None
    bwrap_ver = _bwrap_version(bwrap)
    command = [
        bwrap,
        "--die-with-parent",
        "--new-session",
        "--unshare-all",
        "--cap-drop",
        "ALL",
        "--clearenv",
    ]
    for directory in ("/usr", "/bin", "/lib", "/lib64"):
        if Path(directory).exists():
            command.extend(["--ro-bind", directory, directory])

    # Suporte controlado a bibliotecas do ambiente virtual (.venv/lib) sem expor /home
    pythonpath_entries: list[str] = []
    if sys.prefix != sys.base_prefix:
        venv_root = Path(sys.prefix).resolve()
        for lib_dir_name in ("lib", "lib64"):
            lib_dir = venv_root / lib_dir_name
            if lib_dir.is_dir():
                mount_point = f"/venv_{lib_dir_name}"
                command.extend(["--ro-bind", str(lib_dir), mount_point])
                py_ver_dir = f"python{sys.version_info.major}.{sys.version_info.minor}"
                site_pkg = lib_dir / py_ver_dir / "site-packages"
                if site_pkg.is_dir():
                    pythonpath_entries.append(f"{mount_point}/{py_ver_dir}/site-packages")

    command.extend(["--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp"])
    command.extend(["--bind", str(run_dir), "/workspace", "--chdir", "/workspace"])
    command.extend(
        [
            "--setenv",
            "PATH",
            "/usr/bin:/bin",
            "--setenv",
            "HOME",
            "/tmp",
            "--setenv",
            "TMPDIR",
            "/tmp",
            "--setenv",
            "MPLCONFIGDIR",
            "/tmp",
            "--setenv",
            "PYTHONNOUSERSITE",
            "1",
            "--setenv",
            "PYTHONIOENCODING",
            "utf-8",
            "--setenv",
            "PYTHONUNBUFFERED",
            "1",
        ]
    )
    if pythonpath_entries:
        command.extend(["--setenv", "PYTHONPATH", ":".join(pythonpath_entries)])

    resolved_py = str(python_bin)
    # Se o executável real estiver dentro de /usr ou /bin, usa-o diretamente; caso contrário usa /usr/bin/python3
    if not (resolved_py.startswith("/usr/") or resolved_py.startswith("/bin/")):
        resolved_py = "/usr/bin/python3" if Path("/usr/bin/python3").exists() else resolved_py
    command.extend([resolved_py, f"/workspace/{runner_wrapper_name}"])
    return command, bwrap_ver


def _copy_regular_file(source: Path, destination: Path, *, project_root: Path | None = None) -> None:
    """Copia conteúdo real rejeitando links simbólicos que apontem para fora do projeto."""
    if source.is_symlink() and project_root is not None:
        resolved_target = source.resolve()
        try:
            resolved_target.relative_to(project_root.resolve())
        except ValueError as exc:
            raise PermissionError(
                f"Link simbólico externo não permitido como entrada autorizada: {source.name}"
            ) from exc
    resolved = source.resolve()
    if not resolved.is_file():
        raise FileNotFoundError(source)
    shutil.copyfile(resolved, destination)


def _update_protected_artifact_index(
    runs_parent: Path,
    run_id: str,
    mapping: dict[str, str],
) -> None:
    """Mantém índice local (0600) ligando artifact_id opaco ao nome real apenas na área protegida."""
    index_path = runs_parent / ".artifact_index.json"
    data: dict[str, dict[str, str]] = {}
    if index_path.is_file():
        try:
            loaded = json.loads(index_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                data = loaded
        except Exception:
            data = {}
    data[run_id] = mapping
    index_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.chmod(index_path, 0o600)
def _preserve_instrument_copy(runs_parent: Path, copied_script: Path, script_sha256: str, original_name: str) -> None:
    instruments_dir = runs_parent / "instruments"
    instruments_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(instruments_dir, 0o700)
    preserved = instruments_dir / f"{script_sha256[:16]}_{original_name}"
    if not preserved.exists():
        shutil.copyfile(copied_script, preserved)
        os.chmod(preserved, 0o600)


def run_script(
    script: Path | str,
    *,
    project_root: Path | str,
    authorized_inputs: Iterable[Path | str] = (),
    protected: bool = True,
    canary_tokens: Iterable[str] = (),
    timeout: int = 60,
    authorize_terminal_output: bool = False,
    protected_runs_dir: Path | str | None = None,
) -> RunResult:
    source_script = Path(script).resolve()
    if not source_script.is_file():
        raise FileNotFoundError(source_script)

    base = Path(project_root).resolve()
    if protected:
        runs_parent = Path(protected_runs_dir).resolve() if protected_runs_dir else default_protected_runs_dir(base)
        runs_parent.mkdir(parents=True, exist_ok=True)
        os.chmod(runs_parent, 0o700)
    else:
        runs_parent = base / "runs"
        runs_parent.mkdir(parents=True, exist_ok=True)

    run_dir = Path(tempfile.mkdtemp(prefix="activity_", dir=runs_parent))
    if protected:
        os.chmod(run_dir, 0o700)

    copied_script = run_dir / source_script.name
    _copy_regular_file(source_script, copied_script, project_root=base)
    script_sha256 = sha256_file(copied_script)
    _preserve_instrument_copy(runs_parent, copied_script, script_sha256, source_script.name)
    instrument_ref = f"instrument://{script_sha256[:16]}"

    input_dir = run_dir / "inputs"
    input_dir.mkdir()
    inputs_sha256: list[dict[str, str]] = []
    for idx, item in enumerate(authorized_inputs, 1):
        raw_item = Path(item)
        dest = input_dir / raw_item.name
        _copy_regular_file(raw_item, dest, project_root=base)
        inputs_sha256.append(
            {
                "input_id": f"in_{idx:03d}" if protected else raw_item.name,
                "sha256": sha256_file(dest),
            }
        )

    # Wrapper interno que registra que o processo Python dentro do sandbox efetivamente iniciou
    # e impede importações acidentais de dist-packages do sistema quando um .venv está montado
    marker_name = ".rt_exec_started"
    wrapper_name = ".rt_bootstrap.py"
    (run_dir / wrapper_name).write_text(
        "import os, runpy, sys\n"
        "from pathlib import Path\n"
        "if '/venv_' in os.environ.get('PYTHONPATH', ''):\n"
        "    sys.path[:] = [p for p in sys.path if 'dist-packages' not in p]\n"
        f"Path({marker_name!r}).write_text('started', encoding='utf-8')\n"
        f"sys.argv = [{copied_script.name!r}]\n"
        f"runpy.run_path({copied_script.name!r}, run_name='__main__')\n",
        encoding="utf-8",
    )

    py_resolved = Path(sys.executable).resolve()
    py_ver = platform.python_version()
    libs = _collect_library_versions()
    limitations: list[str] = []

    if protected:
        command, bwrap_ver = _bwrap_command(run_dir, wrapper_name, py_resolved)
        if not command:
            return RunResult(
                returncode=126,
                execution_status="sandbox_unavailable",
                execution_phase="sandbox_unavailable",
                stdout="",
                stderr="bubblewrap não encontrado; execução protegida interrompida sem fallback convencional.",
                run_id=run_dir.name,
                run_dir=_display_run_dir(run_dir, base, protected=True),
                isolation="unavailable",
                isolation_requested=True,
                isolation_established=False,
                execution_started=False,
                initialization_failed=True,
                isolation_mechanism_version=None,
                network_isolated=False,
                canary_check_status="not_checked",
                canary_detected=None,
                output_policy="restrictive",
                executed_script_sha256=script_sha256,
                executed_instrument_ref=instrument_ref,
                inputs_sha256=inputs_sha256,
                python_version=py_ver,
                python_executable_resolved=py_resolved.name,
                relevant_libraries=libs,
                stdout_bytes=0,
                stderr_bytes=0,
                stdout_lines=0,
                stderr_lines=0,
                stdout_sha256="",
                artifacts=[],
                coverage_limitations=["contenção bubblewrap indisponível; execução protegida recusada"],
            )
        isolation = "bubblewrap-unshare-all"
        limitations.extend(
            [
                "não substitui revisão do script nem isola o agente de IA",
                "a integração com o agente de IA permanece externa ao processo",
                "separação no mesmo usuário Unix não substitui isolamento por usuário/VM distinto",
            ]
        )
    else:
        bwrap_ver = None
        command = [str(py_resolved), wrapper_name]
        isolation = "conventional-local"
        limitations.extend(
            [
                "rede não isolada (modo convencional explícito)",
                "o processo pode acessar recursos do usuário permitidos pelo sistema operacional",
            ]
        )

    env = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "PYTHONIOENCODING": "utf-8",
        "PYTHONUNBUFFERED": "1",
    }
    try:
        completed = subprocess.run(
            command,
            cwd=run_dir,
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return RunResult(
            returncode=124,
            execution_status="sandbox_init_failed" if protected else "failed",
            execution_phase="init_failed",
            stdout="",
            stderr=f"Execução interrompida ({type(exc).__name__}).",
            run_id=run_dir.name,
            run_dir=_display_run_dir(run_dir, base, protected=protected),
            isolation="failed" if protected else isolation,
            isolation_requested=protected,
            isolation_established=False,
            execution_started=False,
            initialization_failed=True,
            isolation_mechanism_version=bwrap_ver,
            network_isolated=False,
            canary_check_status="not_checked",
            canary_detected=None,
            output_policy="restrictive" if protected and not authorize_terminal_output else "authorized_sanitized",
            executed_script_sha256=script_sha256,
            executed_instrument_ref=instrument_ref,
            inputs_sha256=inputs_sha256,
            python_version=py_ver,
            python_executable_resolved=py_resolved.name,
            relevant_libraries=libs,
            stdout_bytes=0,
            stderr_bytes=0,
            stdout_lines=0,
            stderr_lines=0,
            stdout_sha256="",
            artifacts=[],
            coverage_limitations=limitations + ["execução interrompida ou falha ao iniciar processo"],
        )

    execution_started = (run_dir / marker_name).is_file()
    if protected and not execution_started:
        # Falha de inicialização do bubblewrap antes de o script Python iniciar
        return RunResult(
            returncode=completed.returncode,
            execution_status="sandbox_init_failed",
            execution_phase="init_failed",
            stdout="",
            stderr="Falha na inicialização do mecanismo de isolamento bubblewrap; o instrumento não foi executado.",
            run_id=run_dir.name,
            run_dir=_display_run_dir(run_dir, base, protected=True),
            isolation="failed",
            isolation_requested=True,
            isolation_established=False,
            execution_started=False,
            initialization_failed=True,
            isolation_mechanism_version=bwrap_ver,
            network_isolated=False,
            canary_check_status="not_checked",
            canary_detected=None,
            output_policy="restrictive",
            executed_script_sha256=script_sha256,
            executed_instrument_ref=instrument_ref,
            inputs_sha256=inputs_sha256,
            python_version=py_ver,
            python_executable_resolved=py_resolved.name,
            relevant_libraries=libs,
            stdout_bytes=0,
            stderr_bytes=0,
            stdout_lines=0,
            stderr_lines=0,
            stdout_sha256="",
            artifacts=[],
            coverage_limitations=limitations + ["falha de inicialização do bubblewrap antes da execução do script"],
        )

    isolation_established = protected and execution_started
    network_isolated = isolation_established
    tokens = [t for t in canary_tokens if t]
    raw_stdout = completed.stdout or ""
    raw_stderr = completed.stderr or ""
    stdout_bytes = len(raw_stdout.encode("utf-8"))
    stderr_bytes = len(raw_stderr.encode("utf-8"))
    stdout_lines = len(raw_stdout.splitlines())
    stderr_lines = len(raw_stderr.splitlines())
    stdout_sha = hashlib.sha256(raw_stdout.encode("utf-8")).hexdigest()

    canary_detected = any((token in raw_stdout or token in raw_stderr) for token in tokens)

    artifacts: list[dict[str, Any]] = []
    researcher_artifacts: list[dict[str, Any]] = []
    artifact_index_map: dict[str, str] = {}
    art_index = 0
    for output in sorted(run_dir.rglob("*")):
        if output.is_symlink():
            limitations.append("link simbólico ignorado na saída do sandbox")
            continue
        if not output.is_file() or "inputs" in output.parts:
            continue
        if output.name in (copied_script.name, ".terminal_log.json", ".researcher_details.json", marker_name, wrapper_name):
            continue
        art_index += 1
        name_has_canary = any(token in output.name for token in tokens)
        if name_has_canary:
            canary_detected = True
        try:
            raw_file = output.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            raw_file = ""
        file_has_canary = any(token in raw_file for token in tokens)
        if file_has_canary:
            canary_detected = True
        art_id = f"art_{art_index:03d}"
        file_sha = sha256_file(output)
        file_size = output.stat().st_size
        if protected:
            artifact_index_map[art_id] = output.name
            researcher_artifacts.append(
                {
                    "artifact_id": art_id,
                    "local_name": "[REDACTED_CANARY_NAME]" if name_has_canary else output.name,
                    "sha256": file_sha,
                    "size_bytes": file_size,
                    "canary_detected": file_has_canary or name_has_canary,
                }
            )
            artifacts.append(
                {
                    "artifact_id": art_id,
                    "path": art_id,
                    "role": "execution_output",
                    "sha256": file_sha,
                    "accessible_to_agent": False,
                    "protected_location": True,
                    "canary_detected": file_has_canary or name_has_canary,
                }
            )
        else:
            artifacts.append(
                {
                    "artifact_id": art_id,
                    "path": _display_run_dir(output, base, protected=False),
                    "role": "execution_output",
                    "sha256": file_sha,
                    "size_bytes": file_size,
                    "accessible_to_agent": True,
                    "protected_location": False,
                    "canary_detected": file_has_canary or name_has_canary,
                }
            )

    if protected:
        _update_protected_artifact_index(runs_parent, run_dir.name, artifact_index_map)
        details_file = run_dir / ".researcher_details.json"
        details_file.write_text(
            json.dumps(
                {
                    "run_id": run_dir.name,
                    "executed_script_sha256": script_sha256,
                    "artifacts": researcher_artifacts,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        os.chmod(details_file, 0o600)
        log_file = run_dir / ".terminal_log.json"
        log_file.write_text(
            json.dumps(
                {
                    "returncode": completed.returncode,
                    "executed_script_sha256": script_sha256,
                    "stdout": _redact(raw_stdout, tokens),
                    "stderr": _redact(raw_stderr, tokens),
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        os.chmod(log_file, 0o600)

    if tokens:
        canary_check_status = "checked_detected" if canary_detected else "checked_not_detected"
        final_canary_detected: bool | None = bool(canary_detected)
    else:
        canary_check_status = "not_checked"
        final_canary_detected = None
        limitations.append("verificação de canários não realizada (nenhum canário local configurado)")

    if canary_detected:
        limitations.append("um canário sintético apareceu em saída ou nome de arquivo observável; saída suprimida/sanitizada")

    if protected and not authorize_terminal_output:
        output_policy = "restrictive"
        returned_stdout = "[suprimido pela política restritiva do modo protegido]" if stdout_bytes else ""
        returned_stderr = "[erro suprimido pela política restritiva do modo protegido]" if stderr_bytes else ""
    else:
        output_policy = "authorized_sanitized"
        returned_stdout = _redact(raw_stdout, tokens)
        returned_stderr = _redact(raw_stderr, tokens)

    exec_status = "completed" if completed.returncode == 0 else "failed"
    exec_phase = "completed" if completed.returncode == 0 else "started_failed"
    return RunResult(
        returncode=completed.returncode,
        execution_status=exec_status,
        execution_phase=exec_phase,
        stdout=returned_stdout,
        stderr=returned_stderr,
        run_id=run_dir.name,
        run_dir=_display_run_dir(run_dir, base, protected=protected),
        isolation=isolation,
        isolation_requested=protected,
        isolation_established=isolation_established,
        execution_started=execution_started,
        initialization_failed=False,
        isolation_mechanism_version=bwrap_ver,
        network_isolated=network_isolated,
        canary_check_status=canary_check_status,
        canary_detected=final_canary_detected,
        output_policy=output_policy,
        executed_script_sha256=script_sha256,
        executed_instrument_ref=instrument_ref,
        inputs_sha256=inputs_sha256,
        python_version=py_ver,
        python_executable_resolved=py_resolved.name,
        relevant_libraries=libs,
        stdout_bytes=stdout_bytes,
        stderr_bytes=stderr_bytes,
        stdout_lines=stdout_lines,
        stderr_lines=stderr_lines,
        stdout_sha256=stdout_sha,
        artifacts=artifacts,
        coverage_limitations=limitations,
    )


def list_protected_runs(
    project_root: Path | str,
    *,
    protected_runs_dir: Path | str | None = None,
) -> list[dict[str, Any]]:
    """Lista execuções protegidas disponíveis para revisão local do pesquisador."""
    base = Path(project_root).resolve()
    runs_parent = Path(protected_runs_dir).resolve() if protected_runs_dir else default_protected_runs_dir(base)
    if not runs_parent.is_dir():
        return []
    entries: list[dict[str, Any]] = []
    for run_dir in sorted(runs_parent.iterdir(), reverse=True):
        if not run_dir.is_dir() or not run_dir.name.startswith("activity_"):
            continue
        files = [
            f.name
            for f in sorted(run_dir.iterdir())
            if f.is_file() and f.name not in (".terminal_log.json", ".researcher_details.json", ".rt_exec_started", ".rt_bootstrap.py")
        ]
        entries.append({"run_id": run_dir.name, "files": files})
    return entries


def release_protected_artifact(
    project_root: Path | str,
    run_id: str,
    filename: str,
    *,
    canary_tokens: Iterable[str] = (),
    protected_runs_dir: Path | str | None = None,
) -> dict[str, Any]:
    """Transfere explicitamente um arquivo da área protegida para results/released/."""
    base = Path(project_root).resolve()
    runs_parent = Path(protected_runs_dir).resolve() if protected_runs_dir else default_protected_runs_dir(base)
    if "/" in run_id or "\\" in run_id or ".." in run_id:
        raise ValueError("run_id inválido.")
    if "/" in filename or "\\" in filename or ".." in filename:
        raise ValueError("Nome de arquivo inválido.")

    source = runs_parent / run_id / filename
    if source.is_symlink():
        raise PermissionError("Transferência bloqueada: links simbólicos não podem ser liberados.")
    source = source.resolve()
    if not source.is_file():
        raise FileNotFoundError(f"Artefato protegido não encontrado: {run_id}/{filename}")

    content = source.read_text(encoding="utf-8", errors="ignore")
    for token in canary_tokens:
        if token and token in content:
            raise PermissionError(
                "Transferência bloqueada: canário sintético detectado no arquivo de saída."
            )
    if SENSITIVE_VALUE_RE.search(content):
        raise PermissionError(
            "Transferência bloqueada: padrão sensível detectado no arquivo de saída."
        )

    released_dir = base / "results" / "released"
    released_dir.mkdir(parents=True, exist_ok=True)
    destination = released_dir / f"{run_id}_{filename}"
    shutil.copyfile(source, destination)
    return {
        "path": destination.relative_to(base).as_posix(),
        "sha256": sha256_file(destination),
        "size_bytes": destination.stat().st_size,
        "accessible_to_agent": True,
        "protected_location": False,
        "role": "released_output",
    }


def cleanup_protected_runs(
    project_root: Path | str,
    *,
    keep_last: int = 10,
    dry_run: bool = True,
    protected_runs_dir: Path | str | None = None,
) -> dict[str, Any]:
    """Política de retenção controlada: identifica e opcionalmente limpa execuções antigas."""
    if keep_last < 0:
        raise ValueError("keep_last deve ser >= 0")
    base = Path(project_root).resolve()
    runs_parent = Path(protected_runs_dir).resolve() if protected_runs_dir else default_protected_runs_dir(base)
    if not runs_parent.is_dir():
        return {"dry_run": dry_run, "purged_runs": [], "purged_artifacts": []}

    run_dirs = sorted(
        (d for d in runs_parent.iterdir() if d.is_dir() and d.name.startswith("activity_")),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    to_purge = run_dirs[keep_last:]
    purged_runs: list[str] = []
    purged_artifacts: list[dict[str, str]] = []

    for rdir in to_purge:
        purged_runs.append(rdir.name)
        for item in sorted(rdir.rglob("*")):
            if item.is_file() and "inputs" not in item.parts and item.name not in (".terminal_log.json", ".researcher_details.json", ".rt_exec_started", ".rt_bootstrap.py"):
                purged_artifacts.append({"run_id": rdir.name, "sha256": sha256_file(item)})
        if not dry_run:
            shutil.rmtree(rdir, ignore_errors=False)

    return {"dry_run": dry_run, "purged_runs": purged_runs, "purged_artifacts": purged_artifacts}
