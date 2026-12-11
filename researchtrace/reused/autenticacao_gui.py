#!/usr/bin/env python3
# Reaproveitado e generalizado de Workspace_GEPES/ferramentas/autenticacao_gui.py.
# Origem registrada em docs/ORIGENS_COMPONENTES.md; adaptado para permitir que
# qualquer pesquisador configure seu próprio servidor PostgreSQL sem IPs fixos.
"""Janela gráfica local de autenticação PostgreSQL do ResearchTrace.

Credenciais são coletadas exclusivamente via interface gráfica local (Tkinter)
e mantidas apenas na memória volátil do processo durante a sessão ativa.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable


class ErroAutenticacaoCancelada(RuntimeError):
    """Exceção levantada quando o pesquisador cancela a janela ou a GUI não está disponível."""


class CredenciaisSessao:
    """Contêiner em memória volátil para credenciais da sessão PostgreSQL."""

    __slots__ = ("_usuario", "_senha", "_ativa")

    def __init__(self, usuario: str, senha: str) -> None:
        if not usuario or not usuario.strip():
            raise ValueError("O nome de usuário PostgreSQL não pode ser vazio.")
        if not senha:
            raise ValueError("A senha PostgreSQL não pode ser vazia.")
        self._usuario: str = usuario.strip()
        self._senha: str = senha
        self._ativa: bool = True

    @property
    def ativa(self) -> bool:
        return self._ativa and bool(self._usuario) and bool(self._senha)

    def obter_usuario(self) -> str:
        if not self._ativa:
            raise RuntimeError("A sessão de credenciais foi encerrada.")
        return self._usuario

    def obter_senha(self) -> str:
        if not self._ativa:
            raise RuntimeError("A sessão de credenciais foi encerrada.")
        return self._senha

    def limpar(self) -> None:
        """Apaga as credenciais da memória do processo."""
        self._usuario = ""
        self._senha = ""
        self._ativa = False

    def __repr__(self) -> str:
        estado = "ativa" if self._ativa else "encerrada"
        return f"CredenciaisSessao(usuario='***', senha='***', estado='{estado}')"

    def __str__(self) -> str:
        return self.__repr__()


@dataclass
class ConfiguracaoConexaoPostgres:
    """Parâmetros completos de conexão informados localmente pelo pesquisador."""

    host: str
    port: int
    dbname: str
    sslmode: str
    credentials: CredenciaisSessao


def sanitizar_mensagem_erro(
    mensagem: str,
    credenciais: CredenciaisSessao | None = None,
) -> str:
    """Remove senha, usuário ou parâmetros secretos de mensagens de erro."""
    if not mensagem:
        return "Erro não especificado na comunicação com o servidor PostgreSQL."

    texto = str(mensagem)
    if credenciais is not None and credenciais.ativa:
        senha = credenciais.obter_senha()
        usuario = credenciais.obter_usuario()
        if senha:
            texto = texto.replace(senha, "***")
        if usuario and len(usuario) >= 2:
            texto = texto.replace(usuario, "[usuario_autenticado]")

    texto = re.sub(
        r"(?i)(password|passwd|pwd|senha)\s*=\s*([^\s;,'\"]+|\'[^\']*\'|\"[^\"]*\")",
        r"\1=***",
        texto,
    )
    texto = re.sub(r"(?i)postgresql://[^\s@]+@", "postgresql://***:***@", texto)
    return texto.strip()


def solicitar_credenciais_gui(
    host_inicial: str = "localhost",
    porta_inicial: int = 5432,
    banco_inicial: str = "postgres",
    sslmode_inicial: str = "prefer",
    mensagem_erro_anterior: str | None = None,
    usuario_inicial: str = "",
) -> ConfiguracaoConexaoPostgres:
    """Abre janela gráfica local para configurar servidor e credenciais PostgreSQL."""
    try:
        import tkinter as tk
        from tkinter import ttk
    except ImportError as exc:
        raise ErroAutenticacaoCancelada(
            "O módulo gráfico Tkinter não está disponível neste ambiente Python. "
            "No Ubuntu, instale 'python3-tk'."
        ) from exc

    resultado: dict[str, object] = {"confirmado": False}

    try:
        root = tk.Tk()
    except tk.TclError as exc:
        raise ErroAutenticacaoCancelada(
            "Não foi possível abrir a janela gráfica local de autenticação (display indisponível)."
        ) from exc

    root.title("Autenticação PostgreSQL — ResearchTrace")
    root.resizable(False, False)

    frame = ttk.Frame(root, padding=18)
    frame.pack(fill=tk.BOTH, expand=True)

    ttk.Label(
        frame,
        text="Configurar Servidor PostgreSQL (Opcional)",
        font=("Sans", 11, "bold"),
    ).pack(anchor=tk.W, pady=(0, 6))

    if mensagem_erro_anterior:
        tk.Label(
            frame,
            text=sanitizar_mensagem_erro(mensagem_erro_anterior),
            fg="#8B0000",
            bg="#FDECEA",
            wraplength=420,
            justify=tk.LEFT,
            padx=8,
            pady=6,
            relief=tk.SOLID,
            borderwidth=1,
        ).pack(fill=tk.X, pady=(0, 10))

    ttk.Label(
        frame,
        text=(
            "As credenciais permanecem apenas na memória desta sessão local e nunca "
            "são enviadas à IA nem gravadas nos eventos de auditoria."
        ),
        wraplength=420,
        foreground="#555555",
    ).pack(anchor=tk.W, pady=(0, 10))

    form = ttk.Frame(frame)
    form.pack(fill=tk.X, pady=(0, 8))

    var_host = tk.StringVar(value=host_inicial)
    var_porta = tk.StringVar(value=str(porta_inicial))
    var_banco = tk.StringVar(value=banco_inicial)
    var_ssl = tk.StringVar(value=sslmode_inicial)
    var_usuario = tk.StringVar(value=usuario_inicial)
    var_senha = tk.StringVar(value="")

    campos = [
        ("Endereço (Host):", var_host, False),
        ("Porta:", var_porta, False),
        ("Banco de dados:", var_banco, False),
        ("Usuário:", var_usuario, False),
        ("Senha:", var_senha, True),
    ]
    entries: list[ttk.Entry] = []
    for row_idx, (label, var, is_secret) in enumerate(campos):
        ttk.Label(form, text=label).grid(row=row_idx, column=0, sticky=tk.W, pady=4)
        entry = ttk.Entry(form, textvariable=var, show="*" if is_secret else "", width=32)
        entry.grid(row=row_idx, column=1, sticky=tk.EW, padx=(10, 0), pady=4)
        entries.append(entry)

    ttk.Label(form, text="Modo TLS:").grid(row=5, column=0, sticky=tk.W, pady=4)
    cmb_ssl = ttk.Combobox(
        form,
        textvariable=var_ssl,
        values=("verify-full", "require", "prefer", "disable"),
        state="readonly",
        width=29,
    )
    cmb_ssl.grid(row=5, column=1, sticky=tk.EW, padx=(10, 0), pady=4)
    form.columnconfigure(1, weight=1)

    var_mostrar = tk.BooleanVar(value=False)

    def alternar_visibilidade() -> None:
        entries[4].configure(show="" if var_mostrar.get() else "*")

    ttk.Checkbutton(
        frame,
        text="Mostrar senha localmente",
        variable=var_mostrar,
        command=alternar_visibilidade,
    ).pack(anchor=tk.W, pady=(0, 8))

    lbl_validacao = ttk.Label(frame, text="", foreground="#B00020")
    lbl_validacao.pack(anchor=tk.W, pady=(0, 6))

    def confirmar(_event: object = None) -> None:
        host = var_host.get().strip()
        banco = var_banco.get().strip()
        usuario = var_usuario.get().strip()
        senha = var_senha.get()
        try:
            porta = int(var_porta.get().strip())
            if not (1 <= porta <= 65535):
                raise ValueError
        except ValueError:
            lbl_validacao.configure(text="Informe uma porta TCP válida (1-65535).")
            return
        if not host or not banco or not usuario or not senha:
            lbl_validacao.configure(text="Preencha endereço, banco, usuário e senha.")
            return
        resultado["confirmado"] = True
        resultado["host"] = host
        resultado["porta"] = porta
        resultado["banco"] = banco
        resultado["ssl"] = var_ssl.get().strip() or "prefer"
        resultado["usuario"] = usuario
        resultado["senha"] = senha
        var_senha.set("")
        root.destroy()

    def cancelar(_event: object = None) -> None:
        resultado["confirmado"] = False
        var_senha.set("")
        root.destroy()

    botoes = ttk.Frame(frame)
    botoes.pack(fill=tk.X, pady=(4, 0))
    ttk.Button(botoes, text="Cancelar", command=cancelar).pack(side=tk.RIGHT, padx=(8, 0))
    ttk.Button(botoes, text="Conectar", command=confirmar).pack(side=tk.RIGHT)

    root.bind("<Return>", confirmar)
    root.bind("<Escape>", cancelar)
    root.protocol("WM_DELETE_WINDOW", cancelar)

    root.update_idletasks()
    largura = max(460, root.winfo_reqwidth())
    altura = root.winfo_reqheight()
    pos_x = max(0, (root.winfo_screenwidth() - largura) // 2)
    pos_y = max(0, (root.winfo_screenheight() - altura) // 2)
    root.geometry(f"{largura}x{altura}+{pos_x}+{pos_y}")

    entries[3 if not usuario_inicial else 4].focus_set()
    root.mainloop()

    if not resultado["confirmado"]:
        raise ErroAutenticacaoCancelada("Autenticação cancelada pelo pesquisador na janela gráfica.")

    creds = CredenciaisSessao(usuario=str(resultado["usuario"]), senha=str(resultado["senha"]))
    resultado["usuario"] = ""
    resultado["senha"] = ""
    return ConfiguracaoConexaoPostgres(
        host=str(resultado["host"]),
        port=int(resultado["porta"]),  # type: ignore[arg-type]
        dbname=str(resultado["banco"]),
        sslmode=str(resultado["ssl"]),
        credentials=creds,
    )


ProvedorCredenciais = Callable[..., ConfiguracaoConexaoPostgres]
