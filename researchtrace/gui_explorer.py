"""Explorador Visual local do ResearchTrace (fontes locais + PostgreSQL opcional).

Adaptado para uso independente por pesquisadores de qualquer instituição:
- funciona 100% sem PostgreSQL, suportando CSV, XLSX e SQLite locais;
- permite ao pesquisador configurar seu próprio servidor PostgreSQL com
  credenciais mantidas apenas na memória volátil da sessão;
- separa visualização local na tela do pesquisador do que é exposto à IA;
- permite autorizar explicitamente a transferência de saídas protegidas.
"""
from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from dataclasses import asdict
from pathlib import Path
from typing import Any, Iterable

from . import __version__
from .adapters.postgres import build_postgres_conn_kwargs, inspect_postgres_metadata
from .audit import AuditStore
from .reused.autenticacao_gui import CredenciaisSessao, sanitizar_mensagem_erro
from .runner import (
    default_protected_runs_dir,
    list_protected_runs,
    merge_canary_tokens,
    release_protected_artifact,
)
from .sources import infer_source_type, inspect_source, read_tabular


def normalize_explorer_sslmode(sslmode: str | None) -> str | None:
    """Converte a opção padrão 'automático' ou vazio em None para aplicação da política TLS."""
    cleaned = (sslmode or "").strip()
    if not cleaned or cleaned.lower() in ("automático", "automatico"):
        return None
    return cleaned


class ExplorerController:
    """Camada lógica do Explorador Visual, testável sem servidor gráfico."""

    def __init__(self, root: Path | str, *, protected_runs_dir: Path | str | None = None) -> None:
        self.root = Path(root).resolve()
        self.protected_runs_dir = Path(protected_runs_dir).resolve() if protected_runs_dir else None
        self.store = AuditStore(self.root)
        self._pg_credentials: CredenciaisSessao | None = None
        self._pg_metadata: dict[str, Any] | None = None
        self._pg_summary: dict[str, Any] = {"connected": False}

    def list_local_sources(self) -> list[dict[str, str]]:
        sources: list[dict[str, str]] = []
        for path in sorted(self.root.rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(self.root)
            if any(part.startswith(".") or part in ("runs", "__pycache__") for part in rel.parts):
                continue
            stype = infer_source_type(path)
            if stype in ("csv", "xlsx", "sqlite"):
                sources.append({"path": rel.as_posix(), "source_type": stype})
        return sources

    def inspect_local_source(self, path: Path | str) -> dict[str, Any]:
        info = inspect_source(path, project_root=self.root, include_samples=False)
        return asdict(info)

    def preview_local_source_for_researcher(self, path: Path | str, *, limit: int = 5) -> dict[str, Any]:
        """Prévia local apenas na tela do pesquisador; não grava linhas no AuditStore."""
        target = Path(path).resolve()
        stype = infer_source_type(target)
        if stype in ("csv", "xlsx"):
            return read_tabular(target, limit=limit, authorized=True, project_root=self.root)
        if stype == "sqlite":
            info = inspect_source(target, project_root=self.root, include_samples=False)
            tables = info.metadata.get("tables") or []
            if not tables:
                return {"source": info.location, "columns": [], "rows": [], "table": None}
            first_table = tables[0]
            with closing(sqlite3.connect(f"file:{target}?mode=ro", uri=True)) as conn:
                conn.row_factory = sqlite3.Row
                cur = conn.execute(f'SELECT * FROM "{first_table}" LIMIT ?', (limit,))
                rows = [dict(r) for r in cur.fetchall()]
                cols = [d[0] for d in cur.description or []]
            return {"source": info.location, "table": first_table, "columns": cols, "rows": rows}
        raise ValueError(f"Tipo de fonte sem prévia tabular: {stype}")

    def list_protected_outputs(self) -> list[dict[str, Any]]:
        return list_protected_runs(self.root, protected_runs_dir=self.protected_runs_dir)

    def preview_protected_output_for_researcher(self, run_id: str, filename: str, *, max_chars: int = 4000) -> str:
        """Permite ao pesquisador examinar localmente a saída protegida na GUI antes de liberar."""
        runs_parent = self.protected_runs_dir or default_protected_runs_dir(self.root)
        target = (runs_parent / run_id / filename).resolve()
        if not target.is_file():
            raise FileNotFoundError(f"Arquivo não encontrado: {run_id}/{filename}")
        return target.read_text(encoding="utf-8", errors="replace")[:max_chars]

    def authorize_release(
        self,
        run_id: str,
        filename: str,
        *,
        canary_tokens: Iterable[str] = (),
    ) -> dict[str, Any]:
        released = release_protected_artifact(
            self.root,
            run_id,
            filename,
            canary_tokens=merge_canary_tokens(self.root, canary_tokens),
            protected_runs_dir=self.protected_runs_dir,
        )
        self.store.append_event(
            "artifact_release",
            observed_by="researcher_declared",
            actor="researcher",
            purpose=f"liberação autorizada via Explorador Visual ({run_id}/{filename})",
            parameters={"authorization_channel": "gui_explorer"},
            artifacts=[released],
            validation="gui_action_unverified_identity",
        )
        return released

    def connect_postgres(
        self,
        *,
        host: str,
        port: int,
        dbname: str,
        sslmode: str,
        usuario: str,
        senha: str,
        schema: str = "public",
    ) -> dict[str, Any]:
        creds = CredenciaisSessao(usuario=usuario, senha=senha)
        conn_kwargs = build_postgres_conn_kwargs(
            host=host.strip(),
            port=int(port),
            dbname=dbname.strip(),
            credentials=creds,
            sslmode=normalize_explorer_sslmode(sslmode),
        )
        try:
            metadata = inspect_postgres_metadata(conn_kwargs, schema=schema, credentials=creds)
        except Exception as exc:
            creds.limpar()
            raise RuntimeError(sanitizar_mensagem_erro(str(exc), creds)) from None
        self.disconnect_postgres()
        self._pg_credentials = creds
        self._pg_metadata = metadata
        self._pg_summary = {
            "connected": True,
            "host": host.strip(),
            "port": int(port),
            "dbname": dbname.strip(),
            "sslmode": conn_kwargs["sslmode"],
            "table_count": len(metadata.get("tables", [])),
        }
        self.store.append_event(
            "postgres_metadata_session",
            observed_by="automatic",
            actor="researcher",
            tool="ResearchTrace Explorer",
            purpose="conexão somente leitura para inspeção de metadados PostgreSQL",
            parameters={"sslmode": self._pg_summary["sslmode"], "table_count": self._pg_summary["table_count"]},
            coverage=["credenciais e DSN mantidos apenas em memória volátil; registros não enviados à IA"],
        )
        return metadata

    def disconnect_postgres(self) -> None:
        if self._pg_credentials is not None:
            self._pg_credentials.limpar()
        self._pg_credentials = None
        self._pg_metadata = None
        self._pg_summary = {"connected": False}

    @property
    def postgres_status(self) -> dict[str, Any]:
        return dict(self._pg_summary)


def launch_explorer(root: Path | str) -> int:
    """Inicia a janela Tkinter do Explorador Visual local."""
    try:
        import tkinter as tk
        from tkinter import filedialog, messagebox, ttk
    except ImportError:
        print(
            "Tkinter não está disponível neste ambiente Python. No Ubuntu, instale 'python3-tk'.",
        )
        return 1

    try:
        win = tk.Tk()
    except tk.TclError:
        print("Display gráfico indisponível para abrir o Explorador Visual.")
        return 1

    controller = ExplorerController(root)
    win.title(f"ResearchTrace {__version__} — Explorador Visual de Fontes")
    win.geometry("920x620")

    notebook = ttk.Notebook(win)
    notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

    # --- Aba 1: Fontes Locais e Saídas Protegidas ---
    tab_local = ttk.Frame(notebook, padding=10)
    notebook.add(tab_local, text="Fontes Locais e Saídas")

    top_bar = ttk.Frame(tab_local)
    top_bar.pack(fill=tk.X, pady=(0, 8))
    selected_path_var = tk.StringVar(value="")

    ttk.Label(top_bar, text="Arquivo local:").pack(side=tk.LEFT)
    ttk.Entry(top_bar, textvariable=selected_path_var, width=56).pack(side=tk.LEFT, padx=6, fill=tk.X, expand=True)

    txt_local = tk.Text(tab_local, height=18, wrap=tk.WORD)
    txt_local.pack(fill=tk.BOTH, expand=True, pady=(6, 8))

    def show_text(widget: tk.Text, content: str) -> None:
        widget.delete("1.0", tk.END)
        widget.insert("1.0", content)

    def choose_file() -> None:
        chosen = filedialog.askopenfilename(
            title="Selecionar fonte local (CSV, XLSX, SQLite)",
            initialdir=str(controller.root),
            filetypes=[
                ("Fontes tabulares/SQLite", "*.csv *.xlsx *.xlsm *.sqlite *.db"),
                ("Todos os arquivos", "*.*"),
            ],
        )
        if chosen:
            selected_path_var.set(chosen)
            inspect_selected()

    def inspect_selected() -> None:
        raw = selected_path_var.get().strip()
        if not raw:
            return
        try:
            meta = controller.inspect_local_source(raw)
            show_text(txt_local, json.dumps(meta, ensure_ascii=False, indent=2, default=str))
        except Exception as exc:
            messagebox.showerror("Erro ao inspecionar", str(exc))

    def preview_selected() -> None:
        raw = selected_path_var.get().strip()
        if not raw:
            return
        try:
            prev = controller.preview_local_source_for_researcher(raw, limit=5)
            show_text(
                txt_local,
                "PRÉVIA LOCAL (EXCLUSIVA DO PESQUISADOR — NÃO ENVIADA À IA)\n\n"
                + json.dumps(prev, ensure_ascii=False, indent=2, default=str),
            )
        except Exception as exc:
            messagebox.showerror("Erro na prévia", str(exc))

    ttk.Button(top_bar, text="Procurar...", command=choose_file).pack(side=tk.LEFT, padx=3)
    ttk.Button(top_bar, text="Inspecionar Metadados", command=inspect_selected).pack(side=tk.LEFT, padx=3)
    ttk.Button(top_bar, text="Prévia Local (5 linhas)", command=preview_selected).pack(side=tk.LEFT, padx=3)

    prot_frame = ttk.LabelFrame(tab_local, text="Saídas na Área Protegida", padding=8)
    prot_frame.pack(fill=tk.X)
    runs_combo_var = tk.StringVar(value="")
    cmb_runs = ttk.Combobox(prot_frame, textvariable=runs_combo_var, width=65, state="readonly")
    cmb_runs.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))

    def refresh_protected() -> None:
        items: list[str] = []
        for entry in controller.list_protected_outputs():
            for fname in entry["files"]:
                items.append(f"{entry['run_id']}/{fname}")
        cmb_runs["values"] = items
        if items and not runs_combo_var.get():
            runs_combo_var.set(items[0])

    def preview_protected_selected() -> None:
        sel = runs_combo_var.get().strip()
        if "/" not in sel:
            return
        run_id, fname = sel.split("/", 1)
        try:
            content = controller.preview_protected_output_for_researcher(run_id, fname)
            show_text(
                txt_local,
                "SAÍDA PROTEGIDA (EXCLUSIVA DO PESQUISADOR — NÃO ENVIADA À IA)\n\n" + content,
            )
        except Exception as exc:
            messagebox.showerror("Erro", str(exc))

    def release_selected() -> None:
        sel = runs_combo_var.get().strip()
        if "/" not in sel:
            return
        run_id, fname = sel.split("/", 1)
        try:
            rel = controller.authorize_release(run_id, fname)
            messagebox.showinfo("Liberado", f"Arquivo transferido para:\n{rel['path']}")
        except Exception as exc:
            messagebox.showerror("Bloqueado", str(exc))

    ttk.Button(prot_frame, text="Atualizar", command=refresh_protected).pack(side=tk.LEFT, padx=3)
    ttk.Button(prot_frame, text="Examinar Localmente", command=preview_protected_selected).pack(side=tk.LEFT, padx=3)
    ttk.Button(prot_frame, text="Autorizar Liberação", command=release_selected).pack(side=tk.LEFT, padx=3)
    refresh_protected()

    # --- Aba 2: PostgreSQL (Opcional) ---
    tab_pg = ttk.Frame(notebook, padding=10)
    notebook.add(tab_pg, text="PostgreSQL (Opcional)")

    ttk.Label(
        tab_pg,
        text="Configure seu próprio servidor PostgreSQL. Credenciais ficam apenas na memória desta sessão.",
        foreground="#444444",
    ).pack(anchor=tk.W, pady=(0, 8))

    form = ttk.Frame(tab_pg)
    form.pack(fill=tk.X)
    v_host = tk.StringVar(value="localhost")
    v_port = tk.StringVar(value="5432")
    v_db = tk.StringVar(value="postgres")
    v_user = tk.StringVar(value="")
    v_pass = tk.StringVar(value="")
    v_ssl = tk.StringVar(value="automático")

    for idx, (lbl, var, sec) in enumerate(
        [
            ("Endereço (Host):", v_host, False),
            ("Porta:", v_port, False),
            ("Banco:", v_db, False),
            ("Usuário:", v_user, False),
            ("Senha:", v_pass, True),
        ]
    ):
        ttk.Label(form, text=lbl).grid(row=idx, column=0, sticky=tk.W, pady=3)
        ttk.Entry(form, textvariable=var, show="*" if sec else "", width=36).grid(
            row=idx, column=1, sticky=tk.EW, padx=8, pady=3
        )
    ttk.Label(form, text="Modo TLS:").grid(row=5, column=0, sticky=tk.W, pady=3)
    ttk.Combobox(
        form, textvariable=v_ssl, values=("automático", "prefer", "require", "verify-full", "disable"), state="readonly"
    ).grid(row=5, column=1, sticky=tk.EW, padx=8, pady=3)
    form.columnconfigure(1, weight=1)

    txt_pg = tk.Text(tab_pg, height=14, wrap=tk.WORD)
    txt_pg.pack(fill=tk.BOTH, expand=True, pady=(8, 6))

    pg_btns = ttk.Frame(tab_pg)
    pg_btns.pack(fill=tk.X)

    def do_pg_connect() -> None:
        try:
            meta = controller.connect_postgres(
                host=v_host.get(),
                port=int(v_port.get()),
                dbname=v_db.get(),
                sslmode=v_ssl.get(),
                usuario=v_user.get(),
                senha=v_pass.get(),
            )
            v_pass.set("")
            show_text(txt_pg, json.dumps(meta, ensure_ascii=False, indent=2, default=str))
        except Exception as exc:
            v_pass.set("")
            messagebox.showerror("Erro PostgreSQL", str(exc))

    def do_pg_disconnect() -> None:
        controller.disconnect_postgres()
        show_text(txt_pg, "Sessão PostgreSQL encerrada e credenciais removidas da memória.")

    ttk.Button(pg_btns, text="Conectar (Somente Leitura)", command=do_pg_connect).pack(side=tk.LEFT, padx=4)
    ttk.Button(pg_btns, text="Encerrar Sessão", command=do_pg_disconnect).pack(side=tk.LEFT, padx=4)

    def on_close() -> None:
        controller.disconnect_postgres()
        win.destroy()

    win.protocol("WM_DELETE_WINDOW", on_close)
    win.mainloop()
    return 0
