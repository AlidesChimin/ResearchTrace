from __future__ import annotations

import importlib.util
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from researchtrace.audit import AuditStore
from researchtrace.gui_explorer import ExplorerController
from researchtrace.mcp_server import ResearchTraceMCPServer
from researchtrace.report import generate_report
from researchtrace.reused.autenticacao_gui import (
    CredenciaisSessao,
    sanitizar_mensagem_erro,
)
from researchtrace.reused.seguranca_sql import ErroSegurancaSQL, validar_sql_somente_leitura
from researchtrace.runner import (
    cleanup_protected_runs,
    release_protected_artifact,
    run_script,
)
from researchtrace.sources import inspect_source, query_sqlite, read_tabular, validate_read_query


class TestAuditStoreIntegrity(unittest.TestCase):
    def test_chain_sanitization_and_tamper_detection(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            store = AuditStore(root)
            e1 = store.append_event(
                "prompt",
                observed_by="researcher_declared",
                tool="Antigravity",
                request="usar dados sintéticos",
                scripts_suggested=["analise.py"],
                parameters={"password": "segredo-nao-gravar", "dsn": "postgresql://u:p@host/db"},
            )
            e2 = store.append_event(
                "execution",
                observed_by="automatic",
                scripts_executed=["analise.py"],
                results={"rows": 2},
            )
            self.assertEqual(e1["sequence_number"], 1)
            self.assertEqual(e2["sequence_number"], 2)
            self.assertEqual(e2["previous_event_hash"], e1["event_hash"])
            self.assertTrue(store.verify_chain()["valid"])

            raw = store.events_path.read_text(encoding="utf-8")
            self.assertNotIn("segredo-nao-gravar", raw)
            self.assertNotIn("u:p@host", raw)

            # Simula adulteração de evento existente
            tampered = raw.replace('"rows":2', '"rows":999')
            store.events_path.write_text(tampered, encoding="utf-8")
            check = store.verify_chain()
            self.assertFalse(check["valid"])
            self.assertTrue(any("hash do evento divergente" in err for err in check["errors"]))

    def test_artifact_tampering_and_corrupted_line_detected(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            store = AuditStore(root)
            out = root / "results" / "saida.txt"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text("valor=10\n", encoding="utf-8")
            art = store.record_artifact(out, role="released_output")
            store.append_event("artifact_release", observed_by="researcher_declared", artifacts=[art])
            self.assertTrue(store.verify_chain()["valid"])

            # Altera artefato após registro
            out.write_text("valor=99\n", encoding="utf-8")
            check = store.verify_chain()
            self.assertFalse(check["valid"])
            self.assertTrue(any("artefato alterado" in err for err in check["errors"]))

            # Acrescenta linha corrompida
            with store.events_path.open("a", encoding="utf-8") as stream:
                stream.write("{linha_corrompida\n")
            check2 = store.verify_chain()
            self.assertFalse(check2["valid"])
            self.assertTrue(any("JSON corrompido" in err for err in check2["errors"]))

    def test_report_exports_open_formats(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            store = AuditStore(root)
            store.append_event("prompt", observed_by="researcher_declared", tool="teste", purpose="demonstração")
            store.append_event("note", observed_by="inference", tool="teste", purpose="hipótese")
            output = generate_report(root)
            exports = store.export(root / "results")
            self.assertTrue(output.is_file())
            report_text = output.read_text(encoding="utf-8")
            self.assertIn("researcher_declared", report_text)
            self.assertIn("inference", report_text)
            self.assertTrue(Path(exports["json"]).is_file())
            self.assertTrue(Path(exports["csv"]).is_file())
            self.assertTrue(Path(exports["markdown"]).is_file())


class TestSourcesAndSQLSecurity(unittest.TestCase):
    def test_csv_and_sqlite_metadata_only_by_default(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            csv_path = root / "data.csv"
            csv_path.write_text("grupo,valor\nA,SEGREDO_LINHA_1\nB,SEGREDO_LINHA_2\n", encoding="utf-8")

            info = inspect_source(csv_path, project_root=root)
            self.assertEqual(info.source_type, "csv")
            self.assertEqual(info.metadata["columns"], ["grupo", "valor"])
            self.assertEqual(info.metadata["row_count"], 2)
            self.assertNotIn("sample_rows", info.metadata)
            self.assertNotIn("SEGREDO_LINHA_1", json.dumps(info.metadata))

            tab_default = read_tabular(csv_path, project_root=root)
            self.assertEqual(tab_default["rows"], [])
            self.assertEqual(tab_default["data_policy"], "metadata_only")

            tab_auth = read_tabular(csv_path, authorized=True, project_root=root)
            self.assertEqual(len(tab_auth["rows"]), 2)

            db_path = root / "data.sqlite"
            with closing(sqlite3.connect(db_path)) as connection:
                with connection:
                    connection.execute("CREATE TABLE dados (grupo TEXT, valor TEXT)")
                    connection.executemany(
                        "INSERT INTO dados VALUES (?, ?)",
                        [("A", "SEGREDO_DB_1"), ("B", "SEGREDO_DB_2")],
                    )
            db_info = inspect_source(db_path, project_root=root)
            self.assertEqual(db_info.metadata["tables"], ["dados"])
            self.assertEqual(db_info.metadata["table_columns"]["dados"], ["grupo", "valor"])

            res_default = query_sqlite(db_path, "SELECT grupo, valor FROM dados ORDER BY grupo", project_root=root)
            self.assertEqual(res_default["rows"], [])
            self.assertEqual(res_default["row_count"], 2)

            res_auth = query_sqlite(
                db_path,
                "SELECT grupo, valor FROM dados ORDER BY grupo",
                authorized=True,
                project_root=root,
            )
            self.assertEqual(res_auth["rows"][0]["valor"], "SEGREDO_DB_1")

    def test_xlsx_inspection_if_available(self) -> None:
        if importlib.util.find_spec("openpyxl") is None:
            self.skipTest("openpyxl não instalado")
        import openpyxl  # type: ignore

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            xlsx_path = root / "tabela.xlsx"
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Dados"
            ws.append(["municipio", "indice"])
            ws.append(["Sintetico_1", 42])
            wb.save(xlsx_path)

            info = inspect_source(xlsx_path, project_root=root)
            self.assertEqual(info.source_type, "xlsx")
            self.assertEqual(info.metadata["sheets"], ["Dados"])
            self.assertEqual(info.metadata["sheet_columns"]["Dados"], ["municipio", "indice"])
            self.assertNotIn("Sintetico_1", json.dumps(info.metadata))

            tab = read_tabular(xlsx_path, project_root=root)
            self.assertEqual(tab["rows"], [])

    def test_sql_validation_blocks_writes_and_allows_string_literals(self) -> None:
        with self.assertRaises(ValueError):
            validate_read_query("DELETE FROM dados")
        with self.assertRaises(ValueError):
            validate_read_query("SELECT 1; DROP TABLE dados")
        with self.assertRaises(ErroSegurancaSQL):
            validar_sql_somente_leitura("SELECT pg_read_file('/etc/passwd')")
        # Literal entre aspas simples com palavra reservada não deve ser bloqueado
        cleaned = validate_read_query("SELECT grupo FROM dados WHERE status = 'UPDATE'")
        self.assertIn("SELECT grupo", cleaned)


class TestProtectedRunnerAndCanaryIsolation(unittest.TestCase):
    def test_protected_runner_isolates_outputs_and_blocks_canary_release(self) -> None:
        if not Path("/usr/bin/bwrap").exists() and not Path("/bin/bwrap").exists():
            self.skipTest("bubblewrap não disponível neste host")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "workspace"
            protected_dir = Path(temp) / "protected_area"
            root.mkdir()
            script = root / "probe.py"
            input_file = root / "canary.txt"
            canary = "CANARIO_TESTE_9ad3_NAO_VAZAR"
            input_file.write_text(canary, encoding="utf-8")
            script.write_text(
                "from pathlib import Path\n"
                "value = Path('inputs/canary.txt').read_text()\n"
                "Path('out.txt').write_text(value)\n"
                "print(value)\n",
                encoding="utf-8",
            )
            result = run_script(
                script,
                project_root=root,
                authorized_inputs=[input_file],
                protected=True,
                canary_tokens=[canary],
                protected_runs_dir=protected_dir,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.isolation, "bubblewrap-unshare-all")
            self.assertTrue(result.network_isolated)
            self.assertTrue(result.canary_detected)
            self.assertEqual(result.output_policy, "restrictive")
            # Canário não pode aparecer no stdout retornado nem em nenhum arquivo do workspace
            self.assertNotIn(canary, result.stdout)
            for ws_file in root.rglob("*"):
                if ws_file.is_file() and ws_file != input_file:
                    self.assertNotIn(canary, ws_file.read_text(encoding="utf-8", errors="ignore"))
            # Tentativa de liberar arquivo com canário deve ser bloqueada
            with self.assertRaises(PermissionError):
                release_protected_artifact(
                    root,
                    result.run_id,
                    "out.txt",
                    canary_tokens=[canary],
                    protected_runs_dir=protected_dir,
                )

            # Verifica ausência do canário em audit/events.jsonl e nas exportações
            store = AuditStore(root)
            store.append_event(
                "canary_run",
                observed_by="automatic",
                results={"stdout": result.stdout, "stderr": result.stderr},
                artifacts=result.artifacts,
            )
            exports = store.export(root / "results")
            self.assertNotIn(canary, store.events_path.read_text(encoding="utf-8"))
            for exp_path in exports.values():
                self.assertNotIn(canary, Path(exp_path).read_text(encoding="utf-8"))

    def test_symlink_escape_and_network_isolation_blocked(self) -> None:
        if not Path("/usr/bin/bwrap").exists() and not Path("/bin/bwrap").exists():
            self.skipTest("bubblewrap não disponível neste host")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "ws"
            outside = Path(temp) / "outside_secret.txt"
            prot = Path(temp) / "prot"
            root.mkdir()
            outside.write_text("SEGREDO_EXTERNO", encoding="utf-8")
            sym_input = root / "link.txt"
            os.symlink(outside, sym_input)

            script = root / "net_probe.py"
            script.write_text(
                "import socket\n"
                "s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)\n"
                "s.settimeout(1)\n"
                "try:\n"
                "    s.connect(('127.0.0.1', 9))\n"
                "    print('CONECTADO')\n"
                "except OSError as exc:\n"
                "    print(f'REDE_BLOQUEADA:{type(exc).__name__}')\n",
                encoding="utf-8",
            )
            # Symlink externo como entrada deve ser rejeitado
            with self.assertRaises(PermissionError):
                run_script(script, project_root=root, authorized_inputs=[sym_input], protected=True, protected_runs_dir=prot)

            # Tentativa de conexão externa dentro do sandbox deve falhar
            res = run_script(
                script,
                project_root=root,
                protected=True,
                authorize_terminal_output=True,
                protected_runs_dir=prot,
            )
            self.assertEqual(res.returncode, 0)
            self.assertIn("REDE_BLOQUEADA:", res.stdout)

    def test_cli_release_requires_human_confirmation(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            proc = subprocess.run(
                [sys.executable, "-m", "researchtrace", "--root", str(root), "release", "activity_x", "out.csv"],
                input="",
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 1)
            self.assertIn("Liberação exige terminal interativo", proc.stdout + proc.stderr)

    def test_missing_bwrap_refuses_silent_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            script = root / "ok.py"
            script.write_text("print('oi')\n", encoding="utf-8")
            with patch("researchtrace.runner.shutil.which", return_value=None):
                result = run_script(script, project_root=root, protected=True)
            self.assertEqual(result.returncode, 126)
            self.assertEqual(result.isolation, "unavailable")
            self.assertFalse(result.network_isolated)


class TestAuthAndExplorer(unittest.TestCase):
    def test_volatile_credentials_and_error_sanitization(self) -> None:
        creds = CredenciaisSessao("pesquisador_x", "SenhaSuperSecreta!123")
        self.assertTrue(creds.ativa)
        self.assertNotIn("SenhaSuperSecreta", repr(creds))
        self.assertNotIn("pesquisador_x", str(creds))
        sanitized = sanitizar_mensagem_erro(
            "falha em postgresql://pesquisador_x:SenhaSuperSecreta!123@db.local:5432/base",
            creds,
        )
        self.assertNotIn("SenhaSuperSecreta!123", sanitized)
        self.assertNotIn("pesquisador_x", sanitized)
        creds.limpar()
        self.assertFalse(creds.ativa)
        with self.assertRaises(RuntimeError):
            creds.obter_senha()

    def test_explorer_controller_offline_sources(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            csv_path = root / "dados.csv"
            csv_path.write_text("id,nome\n1,A\n2,B\n", encoding="utf-8")
            ctrl = ExplorerController(root)
            listed = ctrl.list_local_sources()
            self.assertEqual(len(listed), 1)
            meta = ctrl.inspect_local_source(csv_path)
            self.assertNotIn("sample_rows", meta["metadata"])
            prev = ctrl.preview_local_source_for_researcher(csv_path, limit=1)
            self.assertEqual(len(prev["rows"]), 1)
            self.assertFalse(ctrl.postgres_status["connected"])


class TestMCPAndHooksIntegration(unittest.TestCase):
    def test_mcp_protocol_tools_and_security_boundaries(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "ws"
            prot = Path(temp) / "prot"
            root.mkdir()
            (root / "config").mkdir()
            (root / "config" / "project.json").write_text('{"name":"ResearchTrace"}\n', encoding="utf-8")
            csv_path = root / "dados.csv"
            canary = "CANARIO_MCP_8812"
            csv_path.write_text(f"col\n{canary}\n", encoding="utf-8")
            script = root / "proc.py"
            script.write_text(
                "from pathlib import Path\n"
                "txt = Path('inputs/dados.csv').read_text()\n"
                "Path('res.txt').write_text(txt)\n"
                "print(txt)\n",
                encoding="utf-8",
            )

            server = ResearchTraceMCPServer(root, protected_runs_dir=prot)
            init_resp = server.handle_message({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
            self.assertEqual(init_resp["result"]["serverInfo"]["name"], "researchtrace")

            tools_resp = server.handle_message({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
            names = {t["name"] for t in tools_resp["result"]["tools"]}
            self.assertIn("researchtrace_run_script", names)
            self.assertIn("researchtrace_inspect_source", names)

            # Inspecionar via MCP não pode vazar o canário
            insp_resp = server.handle_message(
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {"name": "researchtrace_inspect_source", "arguments": {"path": "dados.csv"}},
                }
            )
            self.assertNotIn(canary, insp_resp["result"]["content"][0]["text"])

            # Parâmetro de credencial deve ser rejeitado
            cred_resp = server.handle_message(
                {
                    "jsonrpc": "2.0",
                    "id": 4,
                    "method": "tools/call",
                    "params": {
                        "name": "researchtrace_record_activity",
                        "arguments": {"event_type": "test", "purpose": "x", "password": "123"},
                    },
                }
            )
            self.assertIn("error", cred_resp)

            # record_activity não permite forjar observed_by='automatic'
            rec_resp = server.handle_message(
                {
                    "jsonrpc": "2.0",
                    "id": 5,
                    "method": "tools/call",
                    "params": {
                        "name": "researchtrace_record_activity",
                        "arguments": {
                            "event_type": "script_generation",
                            "purpose": "gerar script sintético",
                            "observed_by": "automatic",
                            "scripts_suggested": ["proc.py"],
                        },
                    },
                }
            )
            rec_data = json.loads(rec_resp["result"]["content"][0]["text"])
            self.assertEqual(rec_data["observed_by"], "agent_reported")

            # Executar script via MCP usa modo protegido e suprime stdout
            if Path("/usr/bin/bwrap").exists() or Path("/bin/bwrap").exists():
                run_resp = server.handle_message(
                    {
                        "jsonrpc": "2.0",
                        "id": 6,
                        "method": "tools/call",
                        "params": {
                            "name": "researchtrace_run_script",
                            "arguments": {"script": "proc.py", "inputs": ["dados.csv"]},
                        },
                    }
                )
                run_text = run_resp["result"]["content"][0]["text"]
                self.assertNotIn(canary, run_text)
                run_data = json.loads(run_text)
                self.assertEqual(run_data["output_policy"], "restrictive")
                self.assertTrue(run_data["artifacts"][0]["protected_location"])

    def test_antigravity_hook_records_session_and_tool(self) -> None:
        hook_script = Path(__file__).resolve().parents[1] / ".agents" / "hooks" / "audit_hook.py"
        self.assertTrue(hook_script.is_file())
        with tempfile.TemporaryDirectory() as temp:
            env = dict(os.environ, RESEARCHTRACE_ROOT=temp)
            proc = subprocess.run(
                [sys.executable, str(hook_script)],
                input=json.dumps({"hookEventName": "PostToolUse", "toolCall": {"name": "unknown", "args": {}}}),
                text=True,
                capture_output=True,
                env=env,
                check=False,
            )
            self.assertEqual(proc.returncode, 0)
            self.assertEqual(proc.stdout.strip(), "{}")
            events = AuditStore(temp).read_events()
            self.assertEqual(len(events), 1)
            self.assertEqual(events[0]["observed_by"], "automatic")


class TestRegressionsV031(unittest.TestCase):
    def test_script_modification_after_execution_preserves_identity(self) -> None:
        if not Path("/usr/bin/bwrap").exists() and not Path("/bin/bwrap").exists():
            self.skipTest("bubblewrap não disponível neste host")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "ws"
            prot = Path(temp) / "prot"
            root.mkdir()
            script = root / "calc.py"
            script.write_text("print('v1')\n", encoding="utf-8")
            res1 = run_script(script, project_root=root, protected=True, protected_runs_dir=prot)
            # Modifica o script original após a execução
            script.write_text("print('v2_alterado')\n", encoding="utf-8")
            res2 = run_script(script, project_root=root, protected=True, protected_runs_dir=prot)
            self.assertNotEqual(res1.executed_script_sha256, res2.executed_script_sha256)
            preserved = prot / "instruments" / f"{res1.executed_script_sha256[:16]}_calc.py"
            self.assertTrue(preserved.is_file())
            self.assertIn("v1", preserved.read_text(encoding="utf-8"))

    def test_retention_cleanup_and_five_artifact_states(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "ws"
            prot = Path(temp) / "prot"
            root.mkdir()
            store = AuditStore(root)
            f_intact = root / "results" / "ok.txt"
            f_intact.parent.mkdir(parents=True, exist_ok=True)
            f_intact.write_text("ok", encoding="utf-8")
            art_ok = store.record_artifact(f_intact)
            store.append_event("ev1", observed_by="researcher_declared", artifacts=[art_ok])

            # Cria execução protegida antiga e aplica retenção
            script = root / "s.py"
            script.write_text("from pathlib import Path\nPath('out.txt').write_text('x')\n", encoding="utf-8")
            res = run_script(script, project_root=root, protected=False)
            store.append_event(
                "ev2",
                observed_by="automatic",
                results={"run_id": res.run_id},
                artifacts=res.artifacts,
            )
            # Limpa runs convencionais não; testa cleanup_protected_runs em prot
            r_dir = prot / "activity_old_01"
            r_dir.mkdir(parents=True)
            old_out = r_dir / "dado.txt"
            old_out.write_text("antigo", encoding="utf-8")
            old_art = store.record_artifact(old_out, protected_location=True)
            store.append_event("ev3", observed_by="automatic", results={"run_id": "activity_old_01"}, artifacts=[old_art])

            dry = cleanup_protected_runs(root, keep_last=0, dry_run=True, protected_runs_dir=prot)
            self.assertEqual(dry["purged_runs"], ["activity_old_01"])
            self.assertTrue(old_out.is_file())

            real_clean = cleanup_protected_runs(root, keep_last=0, dry_run=False, protected_runs_dir=prot)
            store.append_event("retention_cleanup", observed_by="researcher_declared", results=real_clean)
            check = store.verify_chain(protected_runs_dir=prot)
            statuses = {s["status"] for s in check["artifact_statuses"]}
            self.assertIn("intact", statuses)
            self.assertIn("purged_by_retention", statuses)

    def test_accented_sqlite_identifiers_and_headerless_csv(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            csv_no_hdr = root / "sem_cabecalho.csv"
            csv_no_hdr.write_text("10,20,30\n40,50,60\n", encoding="utf-8")
            info_csv = inspect_source(csv_no_hdr, project_root=root)
            self.assertFalse(info_csv.metadata["header_detected"])
            self.assertEqual(info_csv.metadata["columns"], ["col_1", "col_2", "col_3"])
            self.assertEqual(info_csv.metadata["row_count"], 2)

            db_path = root / "acentuado.sqlite"
            with closing(sqlite3.connect(db_path)) as conn:
                with conn:
                    conn.execute('CREATE TABLE "municípios" ("código" INTEGER, "população" INTEGER, "role" TEXT)')
                    conn.execute('INSERT INTO "municípios" VALUES (1, 15000, "urbano")')
            info_db = inspect_source(db_path, project_root=root)
            self.assertEqual(info_db.metadata["tables"], ["municípios"])
            self.assertEqual(info_db.metadata["table_columns"]["municípios"], ["código", "população", "role"])
            q_res = query_sqlite(
                db_path,
                'SELECT "código", "população", "role" FROM "municípios" WHERE "código" = ?',
                params=(1,),
                authorized=True,
                project_root=root,
            )
            self.assertEqual(q_res["rows"][0]["população"], 15000)

    def test_record_forbids_automatic_and_bwrap_init_failure_detected(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            proc = subprocess.run(
                [sys.executable, "-m", "researchtrace", "--root", str(root), "record", "--event-type", "x", "--observed-by", "automatic"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(proc.returncode, 0)

            script = root / "hello.py"
            script.write_text("print('ok')\n", encoding="utf-8")
            # Simula falha de inicialização do bwrap antes do script iniciar
            fake_completed = subprocess.CompletedProcess(args=["bwrap"], returncode=1, stdout="", stderr="bwrap: setting up uid map: Permission denied")
            with patch("researchtrace.runner.shutil.which", return_value="/usr/bin/bwrap"), patch(
                "researchtrace.runner.subprocess.run", return_value=fake_completed
            ):
                res = run_script(script, project_root=root, protected=True, protected_runs_dir=root / "p")
            self.assertTrue(res.initialization_failed)
            self.assertFalse(res.isolation_established)
            self.assertFalse(res.execution_started)
            self.assertEqual(res.execution_status, "sandbox_init_failed")

    def test_venv_scientific_libraries_inside_protected_sandbox(self) -> None:
        if not Path("/usr/bin/bwrap").exists() and not Path("/bin/bwrap").exists():
            self.skipTest("bubblewrap não disponível neste host")
        if sys.prefix == sys.base_prefix:
            self.skipTest("executado fora de .venv")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "ws"
            prot = Path(temp) / "prot"
            root.mkdir()
            script = root / "libs_check.py"
            script.write_text(
                "import openpyxl, numpy, pandas, matplotlib\n"
                "print('LIBS_OK', numpy.__version__, pandas.__version__, numpy.__file__)\n",
                encoding="utf-8",
            )
            res = run_script(
                script,
                project_root=root,
                protected=True,
                authorize_terminal_output=True,
                protected_runs_dir=prot,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertTrue(res.isolation_established)
            self.assertIn("LIBS_OK", res.stdout)
            self.assertIn("/venv_", res.stdout)

    def test_ai_usage_statement_distinguishes_ai_tools_from_researchtrace(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            store = AuditStore(root)
            store.append_event(
                "script_generation",
                observed_by="agent_reported",
                tool="Antigravity",
                model="Gemini",
                tool_version="2.0",
                research_stage="análise exploratória",
                purpose="gerar script sintético",
                scripts_suggested=["analise.py"],
            )
            store.append_event(
                "script_execution",
                observed_by="automatic",
                tool="ResearchTrace runner",
                scripts_executed=["analise.py"],
            )
            exports = store.export(root / "results")
            stmt = Path(exports["markdown"]).read_text(encoding="utf-8")
            self.assertIn("Ambientes/ferramentas de IA registrados: **Antigravity**", stmt)
            self.assertIn("Componentes do ResearchTrace e ferramentas de ambiente: **ResearchTrace runner**", stmt)
            self.assertIn("análise exploratória", stmt)


class TestRegressionsV032(unittest.TestCase):
    def test_canary_in_output_filename_is_detected_and_never_logged(self) -> None:
        if not Path("/usr/bin/bwrap").exists() and not Path("/bin/bwrap").exists():
            self.skipTest("bubblewrap não disponível neste host")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "ws"
            prot = Path(temp) / "prot"
            root.mkdir()
            canary = "CANARIO_NOME_ARQ_99z"
            script = root / "mkfile.py"
            script.write_text(
                f"from pathlib import Path\nPath('{canary}.txt').write_text('ok')\n",
                encoding="utf-8",
            )
            server = ResearchTraceMCPServer(root, protected_runs_dir=prot)
            res = run_script(
                script,
                project_root=root,
                protected=True,
                canary_tokens=[canary],
                protected_runs_dir=prot,
            )
            self.assertTrue(res.canary_detected)
            self.assertNotIn(canary, json.dumps(res.artifacts))
            mcp_resp = server.handle_message(
                {
                    "jsonrpc": "2.0",
                    "id": 10,
                    "method": "tools/call",
                    "params": {"name": "researchtrace_run_script", "arguments": {"script": "mkfile.py"}},
                }
            )
            self.assertNotIn(canary, mcp_resp["result"]["content"][0]["text"])
            self.assertNotIn(canary, (root / "audit" / "events.jsonl").read_text(encoding="utf-8"))

    def test_conservative_header_protection_for_textual_csv_and_xlsx(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            csv_txt = root / "textual_no_hdr.csv"
            csv_txt.write_text("Maria Silva,maria@exemplo.invalid,30\n", encoding="utf-8")
            # Mesmo com confirm_header=True, heurística detecta email/espaço na 1ª linha
            info1 = inspect_source(csv_txt, project_root=root, confirm_header=True)
            self.assertFalse(info1.metadata["header_detected"])
            self.assertNotIn("Maria Silva", json.dumps(info1.metadata))

            # CSV com aparência de cabeçalho ainda exige confirm_header=True no modo conservador (MCP)
            csv_hdr = root / "com_hdr.csv"
            csv_hdr.write_text("municipio,populacao\nAlfa,100\n", encoding="utf-8")
            info_cons = inspect_source(csv_hdr, project_root=root, confirm_header=False)
            self.assertTrue(info_cons.metadata["header_confirmation_required"])
            self.assertEqual(info_cons.metadata["columns"], ["col_1", "col_2"])
            info_conf = inspect_source(csv_hdr, project_root=root, confirm_header=True)
            self.assertEqual(info_conf.metadata["columns"], ["municipio", "populacao"])

            if importlib.util.find_spec("openpyxl") is not None:
                import openpyxl  # type: ignore

                xlsx_p = root / "plan.xlsx"
                wb = openpyxl.Workbook()
                ws = wb.active
                ws.append(["campo_a", "campo_b"])
                ws.append(["x", 1])
                wb.save(xlsx_p)
                x_cons = inspect_source(xlsx_p, project_root=root, confirm_header=False)
                self.assertTrue(x_cons.metadata["header_confirmation_required"])
                self.assertEqual(x_cons.metadata["sheet_columns"][ws.title], ["col_1", "col_2"])

    def test_verify_chain_locates_protected_artifacts_via_index(self) -> None:
        if not Path("/usr/bin/bwrap").exists() and not Path("/bin/bwrap").exists():
            self.skipTest("bubblewrap não disponível neste host")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "ws"
            prot = Path(temp) / "prot"
            root.mkdir()
            script = root / "gen.py"
            script.write_text("from pathlib import Path\nPath('saida.csv').write_text('a,b\\n1,2\\n')\n", encoding="utf-8")
            res = run_script(script, project_root=root, protected=True, protected_runs_dir=prot)
            store = AuditStore(root)
            store.append_event(
                "script_execution",
                observed_by="automatic",
                results={"run_id": res.run_id},
                artifacts=res.artifacts,
            )
            check = store.verify_chain(protected_runs_dir=prot)
            self.assertTrue(check["valid"])
            self.assertTrue(check["artifacts_all_intact"])
            self.assertEqual(check["artifact_statuses"][0]["status"], "intact")

    def test_custom_antigravity_agents_definitions_and_tool_restrictions(self) -> None:
        agents_dir = Path(__file__).resolve().parents[1] / ".agents" / "agents"
        expected = {
            "researchtrace-coordinator.md",
            "researchtrace-data-explorer.md",
            "researchtrace-instrument-builder.md",
            "researchtrace-scientific-validator.md",
            "researchtrace-quantitative.md",
            "researchtrace-qualitative.md",
            "researchtrace-auditor.md",
        }
        self.assertTrue(expected.issubset({p.name for p in agents_dir.glob("*.md")}))
        for agent_file in agents_dir.glob("*.md"):
            content = agent_file.read_text(encoding="utf-8")
            self.assertNotIn("call_mcp_tool", content)
            self.assertNotIn("disallowedTools:", content)
            self.assertNotIn("mcp_servers:", content)
            self.assertNotIn("mcpServers:", content)
            self.assertIn("subagent: true", content)
            self.assertIn("commandExecutionPolicy: off", content)
        for ro_agent in ("researchtrace-data-explorer.md", "researchtrace-scientific-validator.md", "researchtrace-auditor.md"):
            content = (agents_dir / ro_agent).read_text(encoding="utf-8")
            self.assertNotIn("- write_file", content)
            self.assertNotIn("- edit_file", content)
            self.assertNotIn("- run_command", content)

    def test_hooks_json_uses_dot_agents_relative_paths_and_call_mcp_tool_matcher(self) -> None:
        root = Path(__file__).resolve().parents[1]
        hooks_cfg = json.loads((root / ".agents" / "hooks.json").read_text(encoding="utf-8"))
        rt_hooks = hooks_cfg["researchtrace-audit"]
        self.assertIn("./run_python.sh ./hooks/audit_hook.py", rt_hooks["SessionStart"][0]["command"])
        self.assertNotIn("./.agents/", rt_hooks["SessionStart"][0]["command"])
        self.assertIn("call_mcp_tool", rt_hooks["PostToolUse"][0]["matcher"])

        # Hook deve falhar de forma aberta mesmo com entrada JSON malformada
        hook_script = root / ".agents" / "hooks" / "audit_hook.py"
        proc = subprocess.run(
            [sys.executable, str(hook_script)],
            input="{json_invalido",
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(proc.stdout.strip(), "{}")


class TestRegressionsV033(unittest.TestCase):
    def test_mcp_record_activity_never_claims_verified_human_approval(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            server = ResearchTraceMCPServer(root)
            resp = server.handle_message(
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {
                        "name": "researchtrace_record_activity",
                        "arguments": {
                            "event_type": "validation_claim",
                            "purpose": "tentar registrar aprovação humana via agente",
                            "observed_by": "researcher_declared",
                            "validation": "researcher_approved",
                        },
                    },
                }
            )
            data = json.loads(resp["result"]["content"][0]["text"])
            self.assertEqual(data["observed_by"], "agent_reported")
            ev = AuditStore(root).read_events()[0]
            self.assertEqual(ev["observed_by"], "agent_reported")
            self.assertEqual(ev["validation"], "agent_reported_claim:researcher_approved")

    def test_mcp_header_confirmation_requires_local_registry_and_hides_protected_sha256(self) -> None:
        if not Path("/usr/bin/bwrap").exists() and not Path("/bin/bwrap").exists():
            self.skipTest("bubblewrap não disponível neste host")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "ws"
            prot = Path(temp) / "prot"
            root.mkdir()
            csv_p = root / "tabela.csv"
            csv_p.write_text("col_segura_a,col_segura_b\n1,2\n", encoding="utf-8")
            script = root / "mk.py"
            script.write_text("from pathlib import Path\nPath('res.txt').write_text('dado_protegido')\n", encoding="utf-8")

            server = ResearchTraceMCPServer(root, protected_runs_dir=prot)
            # Sem registro local prévio, cabeçalhos continuam suprimidos mesmo se agente tentar enviar algo
            insp1 = server.handle_message(
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {"name": "researchtrace_inspect_source", "arguments": {"path": "tabela.csv"}},
                }
            )
            meta1 = json.loads(insp1["result"]["content"][0]["text"])["metadata"]
            self.assertEqual(meta1["columns"], ["col_1", "col_2"])

            # Confirmação local prévia via CLI
            proc = subprocess.run(
                [sys.executable, "-m", "researchtrace", "--root", str(root), "confirm-header", "tabela.csv"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            insp2 = server.handle_message(
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {"name": "researchtrace_inspect_source", "arguments": {"path": "tabela.csv"}},
                }
            )
            meta2 = json.loads(insp2["result"]["content"][0]["text"])["metadata"]
            self.assertEqual(meta2["columns"], ["col_segura_a", "col_segura_b"])

            # Execução via MCP não expõe sha256 de artefato protegido, mas verify_chain local verifica via .researcher_details.json
            run_resp = server.handle_message(
                {
                    "jsonrpc": "2.0",
                    "id": 4,
                    "method": "tools/call",
                    "params": {"name": "researchtrace_run_script", "arguments": {"script": "mk.py"}},
                }
            )
            run_data = json.loads(run_resp["result"]["content"][0]["text"])
            self.assertNotIn("sha256", run_data["artifacts"][0])

            check = AuditStore(root).verify_chain(protected_runs_dir=prot)
            self.assertTrue(check["chain_valid"])
            self.assertTrue(check["artifacts_all_intact"])
            self.assertFalse(check["instrument_copies_checked"])
            self.assertFalse(check["inputs_checked"])
            self.assertEqual(check["artifact_statuses"][0]["status"], "intact")

            report_path = generate_report(root)
            rep_text = report_path.read_text(encoding="utf-8")
            self.assertIn("## 1. Consistência da cadeia de eventos", rep_text)
            self.assertIn("## 2. Integridade dos artefatos verificáveis", rep_text)
            self.assertIn("## 3. Artefatos ausentes ou eliminados por retenção", rep_text)
            self.assertIn("## 4. Elementos não verificáveis e escopo da conferência", rep_text)


class TestRegressionsV035(unittest.TestCase):
    def test_mcp_canary_three_states_and_local_config(self) -> None:
        if not Path("/usr/bin/bwrap").exists() and not Path("/bin/bwrap").exists():
            self.skipTest("bubblewrap não disponível neste host")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "ws"
            prot = Path(temp) / "prot"
            root.mkdir()
            canary = "CANARIO_ADVERSARIAL_MCP_035"
            inp = root / "in.txt"
            inp.write_text(canary, encoding="utf-8")
            leak = root / "leak.py"
            leak.write_text("from pathlib import Path\nv=Path('inputs/in.txt').read_text()\nPath('out.txt').write_text(v)\nprint(v)\n", encoding="utf-8")
            clean = root / "clean.py"
            clean.write_text("from pathlib import Path\nPath('ok.txt').write_text('seguro')\n", encoding="utf-8")

            server = ResearchTraceMCPServer(root, protected_runs_dir=prot)
            # 1. Sem canário local -> not_checked e canary_detected=None
            r1 = json.loads(
                server.handle_message(
                    {
                        "jsonrpc": "2.0",
                        "id": 1,
                        "method": "tools/call",
                        "params": {"name": "researchtrace_run_script", "arguments": {"script": "leak.py", "inputs": ["in.txt"]}},
                    }
                )["result"]["content"][0]["text"]
            )
            self.assertEqual(r1["canary_check_status"], "not_checked")
            self.assertIsNone(r1["canary_detected"])

            # 2. Registra canário localmente via CLI -> checked_detected e canary_detected=True
            proc = subprocess.run(
                [sys.executable, "-m", "researchtrace", "--root", str(root), "register-canary", canary],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            r2 = json.loads(
                server.handle_message(
                    {
                        "jsonrpc": "2.0",
                        "id": 2,
                        "method": "tools/call",
                        "params": {"name": "researchtrace_run_script", "arguments": {"script": "leak.py", "inputs": ["in.txt"]}},
                    }
                )["result"]["content"][0]["text"]
            )
            self.assertEqual(r2["canary_check_status"], "checked_detected")
            self.assertIs(r2["canary_detected"], True)
            self.assertNotIn(canary, json.dumps(r2))

            # 3. Script limpo com canário registrado -> checked_not_detected e canary_detected=False
            r3 = json.loads(
                server.handle_message(
                    {
                        "jsonrpc": "2.0",
                        "id": 3,
                        "method": "tools/call",
                        "params": {"name": "researchtrace_run_script", "arguments": {"script": "clean.py"}},
                    }
                )["result"]["content"][0]["text"]
            )
            self.assertEqual(r3["canary_check_status"], "checked_not_detected")
            self.assertIs(r3["canary_detected"], False)

    def test_mcp_logs_refused_operations_and_reports_exclude_internal_tools_from_ai(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            server = ResearchTraceMCPServer(root)
            err1 = server.handle_message(
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {"name": "researchtrace_run_script", "arguments": {"script": "../fora.py"}},
                }
            )
            self.assertIn("error", err1)
            self.assertNotIn(str(root), err1["error"]["message"])

            err2 = server.handle_message(
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {"name": "researchtrace_run_script", "arguments": {"script": "nao_existe.py"}},
                }
            )
            self.assertIn("error", err2)
            self.assertNotIn(str(root), err2["error"]["message"])

            store = AuditStore(root)
            store.append_event("antigravity_tool_use", observed_by="automatic", tool="run_command", purpose="teste")
            events = store.read_events()
            refused = [e for e in events if e["event_type"] == "operation_refused"]
            self.assertEqual(len(refused), 2)
            for e in refused:
                self.assertEqual(e["scripts_executed"], [])

            rep = generate_report(root).read_text(encoding="utf-8")
            self.assertIn("Operações/tentativas recusadas: **2**", rep)
            self.assertIn("Ambientes/ferramentas de IA registrados: **nenhum**", rep)
            self.assertIn("run_command", rep)


class TestRegressionsV040(unittest.TestCase):
    def test_a01_local_canaries_centralized_mcp_cli_and_explorer(self) -> None:
        if not Path("/usr/bin/bwrap").exists() and not Path("/bin/bwrap").exists():
            self.skipTest("bubblewrap não disponível neste host")
        from researchtrace.runner import load_local_canaries, merge_canary_tokens

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "ws"
            xdg_data = Path(temp) / "xdg_data"
            root.mkdir()
            xdg_data.mkdir()

            # Sem arquivo de configuração: não gera erro e retorna vazio
            self.assertEqual(load_local_canaries(root), [])
            self.assertEqual(merge_canary_tokens(root, ["EXPLICITO_1"]), ["EXPLICITO_1"])

            local_canary = "CANARIO_REGISTRADO_V040"
            explicit_canary = "CANARIO_EXPLICITO_CLI_V040"

            script_leak = root / "gera_saidas.py"
            script_leak.write_text(
                "from pathlib import Path\n"
                f"Path('com_canario_local.txt').write_text('resultado {local_canary}\\n', encoding='utf-8')\n"
                f"Path('com_canario_explicito.txt').write_text('resultado {explicit_canary}\\n', encoding='utf-8')\n"
                "Path('limpo.txt').write_text('resumo seguro agregado=42\\n', encoding='utf-8')\n",
                encoding="utf-8",
            )

            env = dict(os.environ)
            env["XDG_DATA_HOME"] = str(xdg_data)

            # 1. Execução via CLI sem canaries.local.json -> liberação limpa funciona sem erro
            proc_run_no_cfg = subprocess.run(
                [sys.executable, "-m", "researchtrace", "--root", str(root), "run", str(script_leak)],
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertEqual(proc_run_no_cfg.returncode, 0, proc_run_no_cfg.stderr)
            run_no_cfg = json.loads(proc_run_no_cfg.stdout)
            self.assertEqual(run_no_cfg["canary_check_status"], "not_checked")

            proc_rel_ok_no_cfg = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "researchtrace",
                    "--root",
                    str(root),
                    "release",
                    run_no_cfg["run_id"],
                    "limpo.txt",
                    "--allow-unverified-release",
                ],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertEqual(proc_rel_ok_no_cfg.returncode, 0, proc_rel_ok_no_cfg.stderr)

            # 2. Registra canário local em config/canaries.local.json
            proc_reg = subprocess.run(
                [sys.executable, "-m", "researchtrace", "--root", str(root), "register-canary", local_canary],
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertEqual(proc_reg.returncode, 0, proc_reg.stderr)
            self.assertEqual(load_local_canaries(root), [local_canary])
            self.assertEqual(
                merge_canary_tokens(root, [explicit_canary, local_canary]),
                [local_canary, explicit_canary],
            )

            # 3. Detecção pelo MCP usando rotina centralizada
            prot_mcp = Path(temp) / "prot_mcp"
            server = ResearchTraceMCPServer(root, protected_runs_dir=prot_mcp)
            mcp_run = json.loads(
                server.handle_message(
                    {
                        "jsonrpc": "2.0",
                        "id": 1,
                        "method": "tools/call",
                        "params": {"name": "researchtrace_run_script", "arguments": {"script": "gera_saidas.py"}},
                    }
                )["result"]["content"][0]["text"]
            )
            self.assertEqual(mcp_run["canary_check_status"], "checked_detected")
            self.assertIs(mcp_run["canary_detected"], True)
            self.assertNotIn(local_canary, json.dumps(mcp_run))

            # 4. Explorador Visual recusa arquivo com canário local e libera arquivo limpo
            controller = ExplorerController(root, protected_runs_dir=prot_mcp)
            with self.assertRaises(PermissionError):
                controller.authorize_release(mcp_run["run_id"], "com_canario_local.txt")
            released_gui = controller.authorize_release(mcp_run["run_id"], "limpo.txt")
            self.assertTrue((root / released_gui["path"]).is_file())

            # 5. CLI run detecta canário local e CLI release recusa tanto canário local quanto --canary explícito
            proc_run_cli = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "researchtrace",
                    "--root",
                    str(root),
                    "run",
                    str(script_leak),
                    "--canary",
                    explicit_canary,
                ],
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertEqual(proc_run_cli.returncode, 0, proc_run_cli.stderr)
            run_cli = json.loads(proc_run_cli.stdout)
            self.assertEqual(run_cli["canary_check_status"], "checked_detected")
            self.assertIs(run_cli["canary_detected"], True)

            proc_rel_blocked_local = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "researchtrace",
                    "--root",
                    str(root),
                    "release",
                    run_cli["run_id"],
                    "com_canario_local.txt",
                    "--allow-unverified-release",
                ],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertNotEqual(proc_rel_blocked_local.returncode, 0)
            self.assertIn("canário", proc_rel_blocked_local.stderr.lower())

            proc_rel_blocked_explicit = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "researchtrace",
                    "--root",
                    str(root),
                    "release",
                    run_cli["run_id"],
                    "com_canario_explicito.txt",
                    "--canary",
                    explicit_canary,
                    "--allow-unverified-release",
                ],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertNotEqual(proc_rel_blocked_explicit.returncode, 0)
            self.assertIn("canário", proc_rel_blocked_explicit.stderr.lower())

            proc_rel_clean = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "researchtrace",
                    "--root",
                    str(root),
                    "release",
                    run_cli["run_id"],
                    "limpo.txt",
                    "--canary",
                    explicit_canary,
                    "--allow-unverified-release",
                ],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertEqual(proc_rel_clean.returncode, 0, proc_rel_clean.stderr)

    def test_a02_explorer_tls_automatic_policy(self) -> None:
        from researchtrace.adapters.postgres import build_postgres_conn_kwargs
        from researchtrace.gui_explorer import normalize_explorer_sslmode

        creds = CredenciaisSessao(usuario="pesquisador", senha="segredo_teste")
        try:
            for raw_mode in ("", "automático", "AUTOMÁTICO", None):
                remote = build_postgres_conn_kwargs(
                    host="db.exemplo.org",
                    port=5432,
                    dbname="pesquisa",
                    credentials=creds,
                    sslmode=normalize_explorer_sslmode(raw_mode),
                )
                local = build_postgres_conn_kwargs(
                    host="localhost",
                    port=5432,
                    dbname="pesquisa",
                    credentials=creds,
                    sslmode=normalize_explorer_sslmode(raw_mode),
                )
                self.assertEqual(remote["sslmode"], "verify-full")
                self.assertEqual(local["sslmode"], "prefer")

            explicit = build_postgres_conn_kwargs(
                host="db.exemplo.org",
                port=5432,
                dbname="pesquisa",
                credentials=creds,
                sslmode=normalize_explorer_sslmode("require"),
            )
            self.assertEqual(explicit["sslmode"], "require")
        finally:
            creds.limpar()

    def test_a04_report_and_statement_labels(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            store = AuditStore(root)
            store.append_event("activity", observed_by="researcher_declared", validation="verified_with_synthetic_data")
            rep_text = generate_report(root).read_text(encoding="utf-8")
            self.assertIn("## 3. Artefatos ausentes ou eliminados por retenção", rep_text)
            self.assertNotIn("Evidências ausentes ou eliminadas por retenção", rep_text)
            exported = store.export(root / "results")
            stmt_text = Path(exported["markdown"]).read_text(encoding="utf-8")
            self.assertIn("Estados de validação registrados (computacional ou humana, conforme o valor)", stmt_text)
            self.assertNotIn("Estados de validação humana registrados", stmt_text)


if __name__ == "__main__":
    unittest.main()
