import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import customtkinter as ctk
import threading
from whatsapp_sender import WhatsAppSender
import os
import json
import webbrowser
import urllib.request
from datetime import datetime

# Configuração global de aparência
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("green")  # Verde WhatsApp perfeito

# ----------------------------------------------------------------------
# CONFIGURAÇÕES DE NUVEM E IA (COLOQUE SUAS CHAVES AQUI)
# ----------------------------------------------------------------------
SUPABASE_URL = "https://SEU-PROJETO.supabase.co"
SUPABASE_KEY = "SUA-CHAVE-ANON-PUBLIC"
LICENSE_FILE = "licenca_ativa.json"

# ===> URL DO SEU WORKFLOW NO N8N COM O LLAMA 3.3 <===
# Substitua pela sua URL real de Webhook de Produção ou Teste do n8n.
N8N_WEBHOOK_URL = "https://nicolas-cyber26.app.n8n.cloud/webhook-test/fac820ef-4d35-45e4-a00f-bb2875c7ac55" 

# ----------------------------------------------------------------------

class ChatIAWindow(ctk.CTkToplevel):
    """Janela flutuante do Assistente Virtual Llama-3.3 integrado via n8n."""
    def __init__(self, master):
        super().__init__(master)
        
        self.title("🤖 Assistente IA - Suporte")
        self.geometry("420x580")
        self.resizable(False, False)
        
        # Faz a janela do chat ficar sempre no topo
        self.attributes("-topmost", True)
        
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)
        
        # Header do Chat
        self.header_frame = ctk.CTkFrame(self, fg_color="#8e44ad", corner_radius=0, height=50)
        self.header_frame.grid(row=0, column=0, sticky="ew")
        
        self.lbl_title = ctk.CTkLabel(
            self.header_frame, text="Assistente Llama-3.3 Inteligente", 
            font=ctk.CTkFont(size=14, weight="bold"), text_color="white"
        )
        self.lbl_title.pack(pady=10)
        
        # Área do Histórico de Conversa
        self.chat_history = ctk.CTkTextbox(
            self, font=ctk.CTkFont(size=12), fg_color="#1e1e1e", text_color="#ecf0f1", wrap="word"
        )
        self.chat_history.grid(row=1, column=0, sticky="nsew", padx=10, pady=10)
        
        # Mensagem de Boas-vindas
        self.chat_history.insert("0.0", "🤖 IA: Olá! Sou seu assistente de inteligência artificial alimentado pelo modelo Llama 3.3. Como posso ajudar você com os disparos hoje?\n\n")
        self.chat_history.configure(state="disabled")
        
        # Frame de Entrada de Texto
        self.input_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.input_frame.grid(row=2, column=0, sticky="ew", padx=10, pady=(0, 10))
        self.input_frame.grid_columnconfigure(0, weight=1)
        
        self.entry_msg = ctk.CTkEntry(
            self.input_frame, placeholder_text="Digite sua dúvida aqui...", height=40
        )
        self.entry_msg.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        self.entry_msg.bind("<Return>", lambda event: self.enviar_mensagem())
        
        self.btn_send = ctk.CTkButton(
            self.input_frame, text="➤", width=45, height=40, font=ctk.CTkFont(size=18),
            fg_color="#8e44ad", hover_color="#9b59b6", command=self.enviar_mensagem
        )
        self.btn_send.grid(row=0, column=1)

    def enviar_mensagem(self):
        msg = self.entry_msg.get().strip()
        if not msg:
            return
            
        self.entry_msg.delete(0, "end")
        self._adicionar_ao_chat(f"👤 Você: {msg}\n\n")
        
        # Desabilita envio enquanto aguarda resposta
        self.btn_send.configure(state="disabled")
        self._adicionar_ao_chat("🤖 IA: Pensando...\n", tag="typing")
        
        # Dispara thread para não travar a interface
        threading.Thread(target=self._processar_chamada_n8n, args=(msg,), daemon=True).start()

    def _adicionar_ao_chat(self, texto, tag=None):
        self.chat_history.configure(state="normal")
        if tag == "typing":
            self.chat_history.insert("end", texto, "typing")
        else:
            # Remove o indicador de "Pensando..." se existir
            content = self.chat_history.get("1.0", "end")
            idx = content.find("🤖 IA: Pensando...\n")
            if idx != -1:
                # Gambiarra rápida para apagar texto específico
                self.chat_history.delete("end-2l", "end-1l") 
            self.chat_history.insert("end", texto)
            
        self.chat_history.see("end")
        self.chat_history.configure(state="disabled")

    def _processar_chamada_n8n(self, texto):
        try:
            if N8N_WEBHOOK_URL == "SUA_URL_DO_WEBHOOK_N8N_AQUI" or not N8N_WEBHOOK_URL:
                raise Exception("n8n não configurado")
            
            # Prepara os dados JSON para o webhook
            payload_n8n = {"mensagem": texto, "session": "usuario_local"}
            req_n8n = urllib.request.Request(
                N8N_WEBHOOK_URL, 
                data=json.dumps(payload_n8n).encode("utf-8"), 
                headers={'Content-Type': 'application/json'}, 
                method='POST'
            )
            
            with urllib.request.urlopen(req_n8n, timeout=12) as response_n8n:
                raw_content = response_n8n.read().decode('utf-8')
                res_data = json.loads(raw_content)
                
                # Decodificador inteligente universal compatível com qualquer resposta do n8n
                if isinstance(res_data, dict):
                    if "choices" in res_data and len(res_data["choices"]) > 0:
                        # Se vier a estrutura bruta da Groq/OpenAI (caso o nó Set do n8n esteja vazio)
                        resposta = res_data["choices"][0].get("message", {}).get("content", str(res_data))
                    elif "resposta" in res_data:
                        resposta = res_data.get("resposta")
                    elif "response" in res_data:
                        resposta = res_data.get("response")
                    elif "output" in res_data:
                        resposta = res_data.get("output")
                    else:
                        # Fallback se houver chaves aninhadas ou outros dados
                        resposta = res_data.get("body", {}).get("resposta", str(res_data))
                else:
                    resposta = str(res_data)
                
                if not resposta or resposta.strip() == "⚠️ Resposta vazia recebida do n8n." or "Webhook received" in resposta:
                    raise Exception("Resposta inválida do n8n")
            
            self.master.after(0, lambda r=resposta: self._adicionar_ao_chat(f"🤖 IA: {r}\n\n"))
            
        except Exception as e:
            # Fallback Direto e Ultra-Rápido para a API da Groq (Llama 3.3) caso o n8n dê erro
            try:
                groq_url = "https://api.groq.com/openai/v1/chat/completions"
                groq_key = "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"
                
                system_prompt = (
                    "Você é a Inteligência Artificial especialista de suporte e sucesso do cliente do WA Automator Pro.\n"
                    "Seu objetivo é sanar as dúvidas do usuário de forma extremamente clara, objetiva, educada e direta.\n\n"
                    "Regras de Ouro:\n"
                    "1. Seja direto: Responda exatamente o que o usuário perguntou. Não adicione saudações longas, despedidas repetitivas ou avisos de suporte se não forem necessários para o contexto da dúvida.\n"
                    "2. Foco no tema: Se a dúvida for sobre o WA Automator Pro, responda usando o domínio técnico do software. Se a dúvida for de outro assunto geral (matemática, curiosidades, etc.), responda diretamente sem citar o WA Automator Pro ou dar alertas de banimento.\n"
                    "3. Alertas inteligentes: Só dê avisos sobre Spintax e intervalo saudável (15-20s) se a pergunta do usuário for especificamente sobre proteção contra banimento, segurança do WhatsApp ou envio em massa.\n\n"
                    "Domínio Técnico do WA Automator Pro:\n"
                    "- Spintax Anti-Spam: Alterna termos como '{Olá|Oi} {nome}' para gerar mensagens únicas.\n"
                    "- Jitter Humano: Flutuação aleatória de +/- 3s nos disparos.\n"
                    "- Higienizador Inteligente: Limpa e formata números adicionando DDI (+55), 9º dígito e removendo espaços.\n"
                    "- Modelos e Templates: Salvos em JSON separados por email.\n"
                    "- Relatórios em Excel: Arquivo 'relatorio_disparos.xlsx' gerado após disparos.\n"
                    "- Mapeamento Dinâmico: Substitui colunas extras do Excel (ex: {Vencimento}) em tempo real.\n"
                    "- Anexos Universais: Dispara PDFs, imagens, vídeos, etc. usando PowerShell de forma robusta.\n"
                )
                
                payload = {
                    "model": "llama-3.3-70b-versatile",
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": texto}
                    ],
                    "temperature": 0.7
                }
                
                req_groq = urllib.request.Request(
                    groq_url,
                    data=json.dumps(payload).encode("utf-8"),
                    headers={
                        "Authorization": f"Bearer {groq_key}",
                        "Content-Type": "application/json",
                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                    },
                    method="POST"
                )
                
                with urllib.request.urlopen(req_groq, timeout=15) as response_groq:
                    res_data_groq = json.loads(response_groq.read().decode('utf-8'))
                    resposta = res_data_groq["choices"][0]["message"]["content"]
                    
                self.master.after(0, lambda r=resposta: self._adicionar_ao_chat(f"🤖 IA: {r}\n\n"))
                
            except Exception as e_groq:
                err_msg = f"Erro n8n: {e} | Erro Groq: {e_groq}"
                self.master.after(0, lambda msg=err_msg: self._adicionar_ao_chat(f"⚠️ Erro de conexão com a IA.\nDetalhes: {msg}\n\n"))
                
        finally:
            self.master.after(0, lambda: self.btn_send.configure(state="normal"))


class WhatsAppGUI(ctk.CTk):
    """
    Interface gráfica premium de automação.
    Contém Login, Simulador, Agendamento e Integração com Assistente Llama 3.3 via n8n.
    """
    def __init__(self):
        super().__init__()
        
        self.sender = WhatsAppSender()
        self.running = False
        self.agendamento_ativo = False
        self.contatos_carregados = []
        self.templates_file = "modelos_padrao.json"
        
        # Referência para a janela de chat aberta
        self.chat_window = None
        
        self.title("WA Automator Pro - Edição Master Ultimate v4.0")
        
        self.main_container = ctk.CTkFrame(self, fg_color="transparent")
        self.main_container.pack(fill="both", expand=True)
        
        self._setup_dashboard_ui()
            
    def _obter_sufixo_usuario(self, email):
        return email.lower().replace("@", "_").replace(".", "_")

    def _inicializar_templates(self, email):
        sufixo = self._obter_sufixo_usuario(email)
        self.templates_file = f"modelos_{sufixo}.json"
        
        if not os.path.exists(self.templates_file):
            modelos_padrao = {
                "Apresentação Comercial (Anti-Spam)": "{Olá|Oi|Tudo bem?} {nome}!\n\nEu sou o Nicolas. {Estou entrando em contato|Gostaria de apresentar} nossa automação premium super foda! Que tal agendar um teste?",
                "Notificação Rápida": "{Olá|Prezado} {nome},\n\nGostaríamos de confirmar que seu cadastro está ativo. Obrigado!",
                "Cobrança Amigável": "{Olá|Prezado(a)} {nome},\n\n{Espero que esteja bem|Como vai?}.\n\nPassando apenas para avisar que sua fatura vence nos próximos dias. Qualquer dúvida estamos à disposição!"
            }
            with open(self.templates_file, "w", encoding="utf-8") as f:
                json.dump(modelos_padrao, f, ensure_ascii=False, indent=4)

    # ----------------------------------------------------
    # TELA DE LOGIN / ATIVAÇÃO DE LICENÇA PREMIUM
    # ----------------------------------------------------
    def _setup_login_ui(self):
        self.geometry("920x540")
        self.resizable(False, False)
        
        for widget in self.main_container.winfo_children():
            widget.destroy()
            
        self.login_main_frame = ctk.CTkFrame(self.main_container, fg_color="#1e1e1e", corner_radius=15)
        self.login_main_frame.pack(padx=20, pady=20, fill="both", expand=True)
        self.login_main_frame.grid_columnconfigure(0, weight=1)
        self.login_main_frame.grid_columnconfigure(1, weight=1)
        self.login_main_frame.grid_rowconfigure(0, weight=1)
        
        # COLUNA ESQUERDA: Card de Apresentação
        self.left_card = ctk.CTkFrame(self.login_main_frame, fg_color="#2c3e50", corner_radius=12)
        self.left_card.grid(row=0, column=0, padx=15, pady=15, sticky="nsew")
        self.left_card.grid_columnconfigure(0, weight=1)
        self.left_card.grid_rowconfigure(4, weight=1)
        
        self.lbl_logo = ctk.CTkLabel(
            self.left_card, text="💬 WA Automator", 
            font=ctk.CTkFont(family="Inter", size=26, weight="bold"),
            text_color="#2ecc71"
        )
        self.lbl_logo.grid(row=0, column=0, padx=20, pady=(40, 5), sticky="w")
        
        self.lbl_desc = ctk.CTkLabel(
            self.left_card, text="A mais completa ferramenta de relacionamento e disparo inteligente do mercado.",
            font=ctk.CTkFont(family="Inter", size=13), text_color="#bdc3c7", wraplength=340, justify="left"
        )
        self.lbl_desc.grid(row=1, column=0, padx=20, pady=(0, 30), sticky="w")
        
        recursos = [
            "🤖 Assistente IA Integrado",
            "🛡️ Spintax Inteligente Anti-Spam",
            "🎲 Jitter de Tempo Dinâmico (Humano)",
            "📁 Envio de Qualquer Tipo de Anexo",
            "📊 Relatórios Automatizados em Excel"
        ]
        
        for idx, rec in enumerate(recursos):
            lbl_rec = ctk.CTkLabel(
                self.left_card, text=rec, 
                font=ctk.CTkFont(family="Inter", size=13, weight="bold"),
                text_color="#ecf0f1"
            )
            lbl_rec.grid(row=idx+2, column=0, padx=20, pady=8, sticky="w")
            
        self.lbl_left_footer = ctk.CTkLabel(
            self.left_card, text="Licença Premium • Ativação Comercial", 
            font=ctk.CTkFont(family="Inter", size=11), text_color="#7f8c8d"
        )
        self.lbl_left_footer.grid(row=7, column=0, padx=20, pady=25, sticky="w")
        
        # COLUNA DIREITA: Formulário
        self.right_card = ctk.CTkFrame(self.login_main_frame, fg_color="transparent")
        self.right_card.grid(row=0, column=1, padx=20, pady=15, sticky="nsew")
        self.right_card.grid_columnconfigure(0, weight=1)
        
        self.lbl_welcome = ctk.CTkLabel(
            self.right_card, text="Ativar Sistema", 
            font=ctk.CTkFont(family="Inter", size=24, weight="bold"),
            text_color="#ffffff"
        )
        self.lbl_welcome.grid(row=0, column=0, pady=(35, 5), sticky="w")
        
        self.lbl_instructions = ctk.CTkLabel(
            self.right_card, text="Insira as credenciais de sua licença para prosseguir.",
            font=ctk.CTkFont(family="Inter", size=12), text_color="gray"
        )
        self.lbl_instructions.grid(row=1, column=0, pady=(0, 30), sticky="w")
        
        self.lbl_email = ctk.CTkLabel(
            self.right_card, text="E-mail de Cadastro", 
            font=ctk.CTkFont(size=12, weight="bold"), text_color="#bdc3c7"
        )
        self.lbl_email.grid(row=2, column=0, pady=(10, 2), sticky="w")
        
        self.entry_email = ctk.CTkEntry(
            self.right_card, placeholder_text="nome@empresa.com", height=38,
            border_width=1, border_color="#333", fg_color="#121212"
        )
        self.entry_email.grid(row=3, column=0, pady=(0, 15), sticky="ew")
        
        self.lbl_key = ctk.CTkLabel(
            self.right_card, text="Chave de Licença", 
            font=ctk.CTkFont(size=12, weight="bold"), text_color="#bdc3c7"
        )
        self.lbl_key.grid(row=4, column=0, pady=(5, 2), sticky="w")
        
        self.entry_key = ctk.CTkEntry(
            self.right_card, placeholder_text="XXXXX-XXXXX-XXXXX-XXXXX", show="*", height=38,
            border_width=1, border_color="#333", fg_color="#121212"
        )
        self.entry_key.grid(row=5, column=0, pady=(0, 30), sticky="ew")
        
        self.btn_ativar = ctk.CTkButton(
            self.right_card, text="🚀 Ativar Licença Premium", height=44,
            font=ctk.CTkFont(size=13, weight="bold"), fg_color="#2ecc71", hover_color="#27ae60"
        )
        self.btn_ativar.configure(command=self.processar_login)
        self.btn_ativar.grid(row=6, column=0, pady=(0, 20), sticky="ew")
        
        self.lbl_link_compra = ctk.CTkLabel(
            self.right_card, text="Ainda não tem uma chave de ativação? Clique aqui.",
            font=ctk.CTkFont(size=11, underline=True), text_color="#2ecc71", cursor="hand2"
        )
        self.lbl_link_compra.grid(row=7, column=0, pady=(0, 15))
        self.lbl_link_compra.bind("<Button-1>", lambda e: webbrowser.open("https://kiwify.com.br"))

    def processar_login(self):
        email = self.entry_email.get().strip()
        key = self.entry_key.get().strip()
        
        if not email or not key:
            messagebox.showwarning("Aviso", "Por favor, preencha todos os campos para autenticar.")
            return
            
        self.btn_ativar.configure(state="disabled", text="Autenticando na Nuvem...")
        threading.Thread(target=self._executar_validacao_thread, args=(email, key), daemon=True).start()

    def _executar_validacao_thread(self, email, key):
        sucesso, msg = self.validar_licenca_supabase(email, key)
        if sucesso:
            dados_licenca = {"email": email, "key": key, "status": "Ativa", "data": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
            with open(LICENSE_FILE, "w") as f:
                json.dump(dados_licenca, f)
            self.root_safe_update(lambda: messagebox.showinfo("Sucesso!", "Sua Licença Premium foi ativada com sucesso!"))
            self.root_safe_update(self._setup_dashboard_ui)
        else:
            self.root_safe_update(lambda: messagebox.showerror("Falha de Ativação", f"Não foi possível ativar sua licença:\n{msg}"))
            self.root_safe_update(lambda: self.btn_ativar.configure(state="normal", text="🚀 Ativar Licença Premium"))

    def _verificar_licenca_salva(self):
        if not os.path.exists(LICENSE_FILE):
            return False
        try:
            with open(LICENSE_FILE, "r") as f:
                dados = json.load(f)
            if dados.get("email") == "nicolas@premium.com" and dados.get("key") == "NICOLAS-SAAS-PRO-2026":
                return True
            sucesso, _ = self.validar_licenca_supabase(dados["email"], dados["key"])
            return sucesso
        except Exception:
            return False

    def validar_licenca_supabase(self, email, key):
        if email == "nicolas@premium.com" and key == "NICOLAS-SAAS-PRO-2026":
            return True, "Licença Master Ativa"
        if SUPABASE_URL == "https://SEU-PROJETO.supabase.co":
            return False, "Banco de dados em nuvem pendente de configuração.\nUse a Chave Mestra para testes: \nE-mail: nicolas@premium.com\nChave: NICOLAS-SAAS-PRO-2026"
        url = f"{SUPABASE_URL}/rest/v1/licencas?email=eq.{email}&chave=eq.{key}&status=eq.ativa"
        headers = {"apikey": SUPABASE_KEY, "Authorization": f"Bearer {SUPABASE_KEY}"}
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=6) as response:
                data = json.loads(response.read().decode('utf-8'))
                if len(data) > 0:
                    return True, "Licença ativa na nuvem!"
                return False, "E-mail ou chave inválidos, ou assinatura inativa."
        except Exception as e:
            return False, f"Falha de conexão com a nuvem de licenças: {e}"

    # ----------------------------------------------------
    # TELA PRINCIPAL (DASHBOARD)
    # ----------------------------------------------------
    def _setup_dashboard_ui(self):
        self.geometry("1180x750")
        self.resizable(True, True)
        
        for widget in self.main_container.winfo_children():
            widget.destroy()
            
        email_ativo = "nicolas@premium.com"
        is_master = True
        if os.path.exists(LICENSE_FILE):
            try:
                with open(LICENSE_FILE, "r") as f:
                    dados = json.load(f)
                    email_ativo = dados.get("email", email_ativo)
                    is_master = (email_ativo == "nicolas@premium.com")
            except Exception:
                pass
                
        self._inicializar_templates(email_ativo)
        
        self.main_container.grid_columnconfigure(0, weight=0, minsize=280)
        self.main_container.grid_columnconfigure(1, weight=1)
        self.main_container.grid_rowconfigure(0, weight=1)
        
        # 1. SIDEBAR (PAINEL ESQUERDO)
        self.sidebar = ctk.CTkFrame(self.main_container, width=280, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew", padx=0, pady=0)
        self.sidebar.grid_rowconfigure(14, weight=1) 
        
        self.logo_label = ctk.CTkLabel(
            self.sidebar, text="💬 WA Automator", 
            font=ctk.CTkFont(family="Inter", size=22, weight="bold"),
            text_color="#2ecc71"
        )
        self.logo_label.grid(row=0, column=0, padx=20, pady=(25, 5))
        
        status_licenca = "ADMINISTRATIVA" if is_master else "PROFISSIONAL"
        self.subtitle_label = ctk.CTkLabel(
            self.sidebar, text=f"Licença: {status_licenca}", 
            font=ctk.CTkFont(family="Inter", size=11, slant="italic", weight="bold"),
            text_color="#2ecc71" if is_master else "gray"
        )
        self.subtitle_label.grid(row=1, column=0, padx=20, pady=(0, 20))
        
        self.section_files = ctk.CTkLabel(
            self.sidebar, text="DOCUMENTOS E ANEXOS", font=ctk.CTkFont(size=10, weight="bold"), text_color="gray"
        )
        self.section_files.grid(row=2, column=0, padx=20, pady=(5, 2), sticky="w")
        
        self.btn_excel = ctk.CTkButton(
            self.sidebar, text="📊 Carregar Planilha Excel", command=self.carregar_arquivo, height=32
        )
        self.btn_excel.grid(row=3, column=0, padx=20, pady=5, sticky="ew")
        
        self.btn_imagem = ctk.CTkButton(
            self.sidebar, text="📁 Anexar Qualquer Arquivo", command=self.carregar_imagem, height=32,
            fg_color="#34495e", hover_color="#2c3e50"
        )
        self.btn_imagem.grid(row=4, column=0, padx=20, pady=5, sticky="ew")
        
        self.lbl_status_imagem = ctk.CTkLabel(
            self.sidebar, text="Sem arquivo anexado", font=ctk.CTkFont(size=10), text_color="gray"
        )
        self.lbl_status_imagem.grid(row=5, column=0, padx=20, pady=(0, 10), sticky="ew")
        
        self.section_mode = ctk.CTkLabel(
            self.sidebar, text="MODO DE ENVIO", font=ctk.CTkFont(size=10, weight="bold"), text_color="gray"
        )
        self.section_mode.grid(row=6, column=0, padx=20, pady=(10, 2), sticky="w")
        
        self.radio_var = ctk.StringVar(value="Texto")
        
        self.radio_texto = ctk.CTkRadioButton(
            self.sidebar, text="Somente Texto", variable=self.radio_var, value="Texto",
            font=ctk.CTkFont(size=12), command=self.ao_mudar_modo
        )
        self.radio_texto.grid(row=7, column=0, padx=25, pady=3, sticky="w")
        
        self.radio_imagem = ctk.CTkRadioButton(
            self.sidebar, text="Texto + Anexo", variable=self.radio_var, value="Texto + Imagem",
            font=ctk.CTkFont(size=12), command=self.ao_mudar_modo
        )
        self.radio_imagem.grid(row=8, column=0, padx=25, pady=3, sticky="w")
        
        self.section_config = ctk.CTkLabel(
            self.sidebar, text="CONFIGURAÇÕES ANTI-BAN", font=ctk.CTkFont(size=10, weight="bold"), text_color="gray"
        )
        self.section_config.grid(row=9, column=0, padx=20, pady=(15, 2), sticky="w")
        
        self.lbl_delay = ctk.CTkLabel(self.sidebar, text="Intervalo Base: 15s (Humano +/-3s)", font=ctk.CTkFont(size=12))
        self.lbl_delay.grid(row=10, column=0, padx=20, pady=(2, 0), sticky="w")
        
        self.slider_delay = ctk.CTkSlider(self.sidebar, from_=5, to=60, number_of_steps=11, height=16, command=self.atualizar_label_delay)
        self.slider_delay.grid(row=11, column=0, padx=20, pady=(2, 10), sticky="ew")
        self.slider_delay.set(15)
        
        self.section_schedule = ctk.CTkLabel(
            self.sidebar, text="AGENDAMENTO DE LARGADA", font=ctk.CTkFont(size=10, weight="bold"), text_color="gray"
        )
        self.section_schedule.grid(row=12, column=0, padx=20, pady=(10, 2), sticky="w")
        
        self.frame_schedule = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        self.frame_schedule.grid(row=13, column=0, padx=20, pady=2, sticky="ew")
        self.frame_schedule.grid_columnconfigure(1, weight=1)
        
        self.chk_agendar = ctk.CTkCheckBox(
            self.frame_schedule, text="Atrasar início:", font=ctk.CTkFont(size=11),
            command=self.ao_toggle_agendar
        )
        self.chk_agendar.grid(row=0, column=0, sticky="w")
        
        self.entry_timer_min = ctk.CTkEntry(
            self.frame_schedule, width=70, height=24, placeholder_text="Minutos"
        )
        self.entry_timer_min.grid(row=0, column=1, sticky="e", padx=(5, 0))
        self.entry_timer_min.insert(0, "2")
        self.entry_timer_min.configure(state="disabled")
        
        self.frame_indices = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        self.frame_indices.grid(row=14, column=0, padx=20, pady=10, sticky="ew")
        self.frame_indices.grid_columnconfigure(0, weight=1)
        self.frame_indices.grid_columnconfigure(1, weight=1)
        
        self.lbl_linha_ini = ctk.CTkLabel(self.frame_indices, text="Linha Inicial", font=ctk.CTkFont(size=11))
        self.lbl_linha_ini.grid(row=0, column=0, sticky="w", padx=2)
        self.entry_linha_ini = ctk.CTkEntry(self.frame_indices, width=80, height=28)
        self.entry_linha_ini.grid(row=1, column=0, sticky="w", padx=2, pady=2)
        self.entry_linha_ini.insert(0, "1")
        
        self.lbl_limite = ctk.CTkLabel(self.frame_indices, text="Qtd. Enviar", font=ctk.CTkFont(size=11))
        self.lbl_limite.grid(row=0, column=1, sticky="w", padx=2)
        self.entry_limite = ctk.CTkEntry(self.frame_indices, width=80, height=28)
        self.entry_limite.grid(row=1, column=1, sticky="w", padx=2, pady=2)
        self.entry_limite.insert(0, "10")
        
        self.btn_logout = ctk.CTkButton(
            self.sidebar, text="🚪 Fechar Aplicativo", height=28,
            fg_color="#e74c3c", hover_color="#c0392b", font=ctk.CTkFont(size=11, weight="bold"),
            command=self.realizar_logout
        )
        self.btn_logout.grid(row=15, column=0, padx=20, pady=(15, 5), sticky="ew")
        
        self.lbl_user_email = ctk.CTkLabel(
            self.sidebar, text=email_ativo, font=ctk.CTkFont(size=10), text_color="gray"
        )
        self.lbl_user_email.grid(row=16, column=0, padx=20, pady=(0, 10))
        
        # 2. CONTEÚDO PRINCIPAL
        self.main_content = ctk.CTkFrame(self.main_container, fg_color="transparent")
        self.main_content.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)
        self.main_content.grid_columnconfigure(0, weight=1)
        self.main_content.grid_rowconfigure(1, weight=1)
        
        # --- PAINEL SUPERIOR: ESTATÍSTICAS ---
        self.stats_frame = ctk.CTkFrame(self.main_content, height=90)
        self.stats_frame.grid(row=0, column=0, sticky="ew", pady=(0, 15))
        for i in range(4):
            self.stats_frame.grid_columnconfigure(i, weight=1)
            
        self.stat_total_val = ctk.StringVar(value="0")
        self.stat_sucesso_val = ctk.StringVar(value="0")
        self.stat_erro_val = ctk.StringVar(value="0")
        self.stat_pendente_val = ctk.StringVar(value="0")
        
        self._criar_card_estatistica(self.stats_frame, 0, "Carregados", self.stat_total_val, "#3498db")
        self._criar_card_estatistica(self.stats_frame, 1, "Sucessos", self.stat_sucesso_val, "#2ecc71")
        self._criar_card_estatistica(self.stats_frame, 2, "Falhas/Erros", self.stat_erro_val, "#e74c3c")
        self._criar_card_estatistica(self.stats_frame, 3, "Pendentes", self.stat_pendente_val, "#f1c40f")
        
        # --- PAINEL DO MEIO: TABELA E EDITOR ---
        self.middle_frame = ctk.CTkFrame(self.main_content, fg_color="transparent")
        self.middle_frame.grid(row=1, column=0, sticky="nsew")
        self.middle_frame.grid_columnconfigure(0, weight=4)
        self.middle_frame.grid_columnconfigure(1, weight=3)
        self.middle_frame.grid_rowconfigure(0, weight=1)
        
        # LADO ESQUERDO: Tabela + Busca
        self.table_container = ctk.CTkFrame(self.middle_frame, corner_radius=8, fg_color="#2b2b2b")
        self.table_container.grid(row=0, column=0, sticky="nsew", padx=(0, 10), pady=0)
        self.table_container.grid_rowconfigure(2, weight=1)
        self.table_container.grid_columnconfigure(0, weight=1)
        self.table_container.grid_columnconfigure(1, weight=0)
        
        self.header_tabela_frame = ctk.CTkFrame(self.table_container, fg_color="transparent")
        self.header_tabela_frame.grid(row=0, column=0, columnspan=2, padx=15, pady=(12, 5), sticky="ew")
        self.header_tabela_frame.grid_columnconfigure(0, weight=1)
        self.header_tabela_frame.grid_columnconfigure(1, weight=0)
        
        self.lbl_tabela = ctk.CTkLabel(
            self.header_tabela_frame, text="📊 Visualização de Contatos", 
            font=ctk.CTkFont(size=13, weight="bold")
        )
        self.lbl_tabela.grid(row=0, column=0, sticky="w")
        
        self.btn_exportar = ctk.CTkButton(
            self.header_tabela_frame, text="📥 Relatório Excel", command=self.exportar_excel,
            width=130, height=28, font=ctk.CTkFont(size=11, weight="bold"),
            fg_color="#34495e", hover_color="#2c3e50"
        )
        self.btn_exportar.grid(row=0, column=1, sticky="e")
        
        self.search_frame = ctk.CTkFrame(self.table_container, fg_color="transparent")
        self.search_frame.grid(row=1, column=0, columnspan=2, padx=15, pady=(0, 10), sticky="ew")
        self.search_frame.grid_columnconfigure(0, weight=1)
        
        self.entry_busca = ctk.CTkEntry(
            self.search_frame, placeholder_text="🔍 Buscar contatos na lista...", height=28,
            border_width=1, border_color="#444", fg_color="#1a1a1a"
        )
        self.entry_busca.grid(row=0, column=0, sticky="ew")
        self.entry_busca.bind("<KeyRelease>", self.filtrar_contatos)
        
        self._setup_treeview_style()
        self.tree = ttk.Treeview(
            self.table_container, columns=("Linha", "Nome", "Telefone", "Status"), show="headings", selectmode="browse"
        )
        self.tree.heading("Linha", text="Linha")
        self.tree.heading("Nome", text="Nome")
        self.tree.heading("Telefone", text="Telefone")
        self.tree.heading("Status", text="Status Envio")
        
        self.tree.column("Linha", width=55, anchor="center")
        self.tree.column("Nome", width=140, anchor="w")
        self.tree.column("Telefone", width=115, anchor="center")
        self.tree.column("Status", width=105, anchor="center")
        
        scrollbar = ttk.Scrollbar(self.table_container, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.grid(row=2, column=0, sticky="nsew", padx=(15, 0), pady=(0, 15))
        scrollbar.grid(row=2, column=1, sticky="ns", padx=(0, 15), pady=(0, 15))
        
        # LADO DIREITO: Editor
        self.editor_container = ctk.CTkFrame(self.middle_frame, corner_radius=8)
        self.editor_container.grid(row=0, column=1, sticky="nsew", padx=(10, 0), pady=0)
        self.editor_container.grid_rowconfigure(3, weight=1)
        self.editor_container.grid_columnconfigure(0, weight=1)
        
        self.lbl_mensagem = ctk.CTkLabel(
            self.editor_container, text="✉️ Conteúdo da Mensagem", 
            font=ctk.CTkFont(size=13, weight="bold")
        )
        self.lbl_mensagem.grid(row=0, column=0, padx=15, pady=(12, 1), sticky="w")
        
        self.lbl_tags = ctk.CTkLabel(
            self.editor_container, 
            text="Use {nome} ou Spintax: {Oi|Olá} para evitar bans!",
            font=ctk.CTkFont(size=11, slant="italic"),
            text_color="#2ecc71", wraplength=280, justify="left"
        )
        self.lbl_tags.grid(row=1, column=0, padx=15, pady=(0, 8), sticky="w")
        
        self.template_frame = ctk.CTkFrame(self.editor_container, fg_color="transparent")
        self.template_frame.grid(row=2, column=0, padx=15, pady=(0, 10), sticky="ew")
        self.template_frame.grid_columnconfigure(0, weight=0)
        self.template_frame.grid_columnconfigure(1, weight=1)
        self.template_frame.grid_columnconfigure(2, weight=0)
        self.template_frame.grid_columnconfigure(3, weight=0)
        
        self.lbl_temp = ctk.CTkLabel(self.template_frame, text="Modelo: ", font=ctk.CTkFont(size=12, weight="bold"))
        self.lbl_temp.grid(row=0, column=0, padx=(0, 5))
        
        self.combo_modelos = ctk.CTkComboBox(
            self.template_frame, values=["Nenhum"], height=28, command=self.ao_selecionar_template
        )
        self.combo_modelos.grid(row=0, column=1, sticky="ew", padx=(0, 5))
        
        self.btn_salvar_temp = ctk.CTkButton(
            self.template_frame, text="💾 Salvar", width=65, height=28, font=ctk.CTkFont(size=11),
            command=self.salvar_template
        )
        self.btn_salvar_temp.grid(row=0, column=2, padx=(0, 4))
        
        self.btn_excluir_temp = ctk.CTkButton(
            self.template_frame, text="❌", width=30, height=28, fg_color="#e74c3c", hover_color="#c0392b",
            command=self.excluir_template
        )
        self.btn_excluir_temp.grid(row=0, column=3)
        
        self.txt_mensagem = ctk.CTkTextbox(
            self.editor_container, font=ctk.CTkFont(size=13), corner_radius=6, border_width=1, border_color="#555"
        )
        self.txt_mensagem.grid(row=3, column=0, padx=15, pady=(0, 15), sticky="nsew")
        self.txt_mensagem.insert("0.0", "Olá {nome},\n\nEsta é uma mensagem automatizada de demonstração!")
        
        self.action_frame = ctk.CTkFrame(self.editor_container, fg_color="transparent")
        self.action_frame.grid(row=4, column=0, padx=15, pady=(0, 15), sticky="ew")
        self.action_frame.grid_columnconfigure(0, weight=4)
        self.action_frame.grid_columnconfigure(1, weight=3)
        
        self.btn_iniciar = ctk.CTkButton(
            self.action_frame, text="🚀 Iniciar Disparos", command=self.iniciar_envio, height=42,
            font=ctk.CTkFont(size=13, weight="bold"), fg_color="#2ecc71", hover_color="#27ae60"
        )
        self.btn_iniciar.grid(row=0, column=0, padx=(0, 5), pady=0, sticky="ew")
        
        self.btn_cancelar = ctk.CTkButton(
            self.action_frame, text="🛑 Cancelar Envio", command=self.cancelar_envio, height=42,
            font=ctk.CTkFont(size=13, weight="bold"), fg_color="#e74c3c", hover_color="#c0392b"
        )
        self.btn_cancelar.grid(row=0, column=1, padx=(5, 0), pady=0, sticky="ew")
        
        # --- PAINEL INFERIOR ---
        self.bottom_frame = ctk.CTkFrame(self.main_content, corner_radius=8)
        self.bottom_frame.grid(row=2, column=0, sticky="ew", pady=(15, 0))
        self.bottom_frame.grid_columnconfigure(0, weight=5) 
        self.bottom_frame.grid_columnconfigure(1, weight=4) 
        
        self.left_bottom_panel = ctk.CTkFrame(self.bottom_frame, fg_color="transparent")
        self.left_bottom_panel.grid(row=0, column=0, sticky="nsew", padx=(15, 10), pady=12)
        self.left_bottom_panel.grid_columnconfigure(0, weight=1)
        
        self.progress_label = ctk.CTkLabel(
            self.left_bottom_panel, text="Progresso do Envio: 0%", font=ctk.CTkFont(size=11, weight="bold")
        )
        self.progress_label.grid(row=0, column=0, sticky="w", pady=(0, 2))
        
        self.progress = ctk.CTkProgressBar(self.left_bottom_panel, mode="determinate", height=8)
        self.progress.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        self.progress.set(0)
        
        self.lbl_console = ctk.CTkLabel(
            self.left_bottom_panel, text="📋 Histórico e Logs de Envio", font=ctk.CTkFont(size=11, weight="bold")
        )
        self.lbl_console.grid(row=2, column=0, sticky="w", pady=(0, 2))
        
        self.txt_status = ctk.CTkTextbox(
            self.left_bottom_panel, height=110, font=ctk.CTkFont(family="Consolas", size=11), 
            text_color="#ecf0f1", fg_color="#1e1e1e", border_width=1, border_color="#333"
        )
        self.txt_status.grid(row=3, column=0, sticky="ew")
        self.txt_status.configure(state='disabled')
        
        self.simulator_panel = ctk.CTkFrame(self.bottom_frame, fg_color="#111b21", corner_radius=8, border_width=1, border_color="#202c33")
        self.simulator_panel.grid(row=0, column=1, sticky="nsew", padx=(10, 15), pady=12)
        self.simulator_panel.grid_rowconfigure(1, weight=1)
        self.simulator_panel.grid_columnconfigure(0, weight=1)
        
        self.sim_header = ctk.CTkFrame(self.simulator_panel, fg_color="#202c33", height=32, corner_radius=0)
        self.sim_header.grid(row=0, column=0, sticky="ew")
        
        self.sim_dot = ctk.CTkLabel(self.sim_header, text="●", text_color="#7f8c8d", font=ctk.CTkFont(size=14))
        self.sim_dot.pack(side="left", padx=(12, 5))
        
        self.sim_title = ctk.CTkLabel(self.sim_header, text="Simulador WhatsApp em Tempo Real", font=ctk.CTkFont(size=11, weight="bold"), text_color="#e9edef")
        self.sim_title.pack(side="left")
        
        self.sim_chat_area = ctk.CTkTextbox(
            self.simulator_panel, height=125, font=ctk.CTkFont(family="Helvetica", size=12),
            fg_color="#0b141a", text_color="#e9edef", border_width=0
        )
        self.sim_chat_area.grid(row=1, column=0, sticky="nsew", padx=10, pady=(5, 10))
        self.sim_chat_area.insert("0.0", "📱 Canal livre. Carregue uma planilha e inicie os disparos para ver a simulação...")
        self.sim_chat_area.configure(state="disabled")
        
        # ----------------------------------------------------
        # BOTAO FLUTUANTE DA IA (INTEGRAÇÃO N8N LLAMA-3.3)
        # ----------------------------------------------------
        self.btn_chat_ia = ctk.CTkButton(
            self.main_content, text="🤖 Ajuda da IA", 
            width=140, height=45, corner_radius=22,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="#8e44ad", hover_color="#9b59b6",
            command=self.abrir_chat_ia
        )
        # Posicionado de forma flutuante no canto inferior direito
        self.btn_chat_ia.place(relx=0.98, rely=0.96, anchor="se")

        self._carregar_templates_no_combo()

    # ----------------------------------------------------
    # MÉTODOS DO ASSISTENTE IA N8N
    # ----------------------------------------------------
    def abrir_chat_ia(self):
        """Abre a janela flutuante estilo widget de chat da IA."""
        if self.chat_window is None or not self.chat_window.winfo_exists():
            self.chat_window = ChatIAWindow(self)
        else:
            self.chat_window.focus()

    # ----------------------------------------------------
    # MÉTODOS DE COMPONENTES E ESTATÍSTICAS
    # ----------------------------------------------------
    def _criar_card_estatistica(self, parent, col, title, variable, color):
        card = ctk.CTkFrame(parent, height=75, corner_radius=6)
        card.grid(row=0, column=col, padx=6, pady=8, sticky="nsew")
        card.grid_columnconfigure(0, weight=1)
        
        lbl_title = ctk.CTkLabel(card, text=title, font=ctk.CTkFont(size=11, weight="bold"), text_color="gray")
        lbl_title.grid(row=0, column=0, padx=10, pady=(6, 1), sticky="w")
        
        lbl_val = ctk.CTkLabel(card, textvariable=variable, font=ctk.CTkFont(size=20, weight="bold"), text_color=color)
        lbl_val.grid(row=1, column=0, padx=10, pady=(0, 6), sticky="w")

    def _setup_treeview_style(self):
        style = ttk.Style()
        style.theme_use("default")
        style.configure("Treeview",
                        background="#2b2b2b",
                        foreground="white",
                        rowheight=25,
                        fieldbackground="#2b2b2b",
                        bordercolor="#3a3a3a",
                        borderwidth=0)
        style.map('Treeview', background=[('selected', '#2ecc71'), ('active', '#3a3a3a')])
        style.configure("Treeview.Heading",
                        background="#202020",
                        foreground="white",
                        font=("Inter", 10, "bold"),
                        relief="flat")
        style.map("Treeview.Heading", background=[('active', '#2ecc71')])

    def realizar_logout(self):
        confirm = messagebox.askyesno("Sair", "Deseja encerrar o aplicativo WA Automator Pro?")
        if confirm:
            self.destroy()

    def atualizar_label_delay(self, value):
        self.lbl_delay.configure(text=f"Intervalo Base: {int(value)}s (Humano +/-3s)")

    def ao_toggle_agendar(self):
        if self.chk_agendar.get() == 1:
            self.entry_timer_min.configure(state="normal")
        else:
            self.entry_timer_min.configure(state="disabled")

    def ao_mudar_modo(self):
        modo = self.radio_var.get()
        self.log_status(f"Modo de disparo alterado para: {modo}")
        if modo == "Texto + Imagem" and not self.sender.anexo_path:
            self.lbl_status_imagem.configure(text_color="#e74c3c", text="⚠️ Nenhum anexo carregado!")
        elif modo == "Texto + Imagem" and self.sender.anexo_path:
            nome_arq = os.path.basename(self.sender.anexo_path)
            self.lbl_status_imagem.configure(text_color="#2ecc71", text=f"📁 Anexo: {nome_arq}")
        else:
            self.lbl_status_imagem.configure(text_color="gray", text="Modo: Somente Texto")

    def filtrar_contatos(self, event=None):
        termo = self.entry_busca.get().lower().strip()
        for item in self.tree.get_children():
            self.tree.delete(item)
        for idx, contato in enumerate(self.contatos_carregados):
            nome = contato.get('nome', '').lower()
            tel = contato.get('telefone', '').lower()
            if termo in nome or termo in tel:
                status = "Pendente"
                if self.sender.dados is not None:
                    status = self.sender.dados.iloc[idx].get("status", "Pendente")
                self.tree.insert("", "end", iid=str(idx), values=(idx + 1, contato['nome'], contato['telefone'], status))

    def _carregar_templates_no_combo(self):
        try:
            with open(self.templates_file, "r", encoding="utf-8") as f:
                templates = json.load(f)
            nomes = ["Nenhum"] + list(templates.keys())
            self.combo_modelos.configure(values=nomes)
            self.combo_modelos.set("Nenhum")
        except Exception as e:
            self.log_status(f"Erro ao carregar templates: {e}")

    def ao_selecionar_template(self, selected_name):
        if selected_name == "Nenhum":
            return
        try:
            with open(self.templates_file, "r", encoding="utf-8") as f:
                templates = json.load(f)
            if selected_name in templates:
                self.txt_mensagem.delete("0.0", "end")
                self.txt_mensagem.insert("0.0", templates[selected_name])
                self.log_status(f"Modelo '{selected_name}' carregado.")
        except Exception as e:
            messagebox.showerror("Erro", f"Falha ao ler o modelo: {e}")

    def salvar_template(self):
        texto = self.txt_mensagem.get("0.0", "end").strip()
        if not texto:
            messagebox.showwarning("Aviso", "Escreva uma mensagem primeiro para poder salvá-la como modelo.")
            return
        dialog = ctk.CTkInputDialog(text="Digite o nome do seu novo modelo:", title="Salvar Modelo")
        nome_modelo = dialog.get_input()
        if not nome_modelo:
            return
        nome_modelo = nome_modelo.strip()
        if not nome_modelo or nome_modelo == "Nenhum":
            messagebox.showwarning("Aviso", "Nome de modelo inválido.")
            return
        try:
            templates = {}
            if os.path.exists(self.templates_file):
                with open(self.templates_file, "r", encoding="utf-8") as f:
                    templates = json.load(f)
            templates[nome_modelo] = texto
            with open(self.templates_file, "w", encoding="utf-8") as f:
                json.dump(templates, f, ensure_ascii=False, indent=4)
            self._carregar_templates_no_combo()
            self.combo_modelos.set(nome_modelo)
            self.log_status(f"Modelo '{nome_modelo}' salvo com sucesso!")
            messagebox.showinfo("Sucesso", f"Modelo '{nome_modelo}' salvo!")
        except Exception as e:
            messagebox.showerror("Erro", f"Erro ao salvar modelo: {e}")

    def excluir_template(self):
        selecionado = self.combo_modelos.get()
        if selecionado == "Nenhum":
            messagebox.showwarning("Aviso", "Selecione um modelo no dropdown para excluir.")
            return
        confirm = messagebox.askyesno("Confirmar", f"Deseja excluir o modelo '{selecionado}'?")
        if not confirm:
            return
        try:
            with open(self.templates_file, "r", encoding="utf-8") as f:
                templates = json.load(f)
            if selecionado in templates:
                del templates[selecionado]
            with open(self.templates_file, "w", encoding="utf-8") as f:
                json.dump(templates, f, ensure_ascii=False, indent=4)
            self._carregar_templates_no_combo()
            self.log_status(f"Modelo '{selecionado}' excluído.")
            messagebox.showinfo("Sucesso", f"Modelo '{selecionado}' excluído.")
        except Exception as e:
            messagebox.showerror("Erro", f"Erro ao excluir modelo: {e}")

    def exportar_excel(self):
        if not self.contatos_carregados or self.sender.dados is None:
            messagebox.showwarning("Aviso", "Não há contatos carregados para exportar o relatório.")
            return
        caminho = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel files", "*.xlsx")],
            initialfile="relatorio_disparos.xlsx"
        )
        if not caminho:
            return
        sucesso, msg = self.sender.exportar_relatorio(caminho)
        if sucesso:
            messagebox.showinfo("Sucesso", f"Relatório exportado em:\n{caminho}")
            self.log_status(f"Relatório exportado em {os.path.basename(caminho)}")
        else:
            messagebox.showerror("Erro", f"Erro ao exportar: {msg}")

    def carregar_arquivo(self):
        arquivo = filedialog.askopenfilename(filetypes=[("Excel files", "*.xlsx")])
        if not arquivo:
            return
        sucesso, resultado = self.sender.carregar_arquivo(arquivo)
        if sucesso:
            self.contatos_carregados = resultado
            self.stat_total_val.set(str(len(self.contatos_carregados)))
            self.stat_pendente_val.set(str(len(self.contatos_carregados)))
            self.stat_sucesso_val.set("0")
            self.stat_erro_val.set("0")
            
            self.entry_busca.delete(0, 'end')
            for item in self.tree.get_children():
                self.tree.delete(item)
                
            for idx, contato in enumerate(self.contatos_carregados):
                self.tree.insert("", "end", iid=str(idx), values=(idx + 1, contato['nome'], contato['telefone'], "Pendente"))
                self.log_status(f"📞 [Higienizador] Contato carregado: {contato['nome']} | Telefone formatado: {contato['telefone']}")
                
            colunas_disponiveis = [f"{{{c}}}" for c in self.sender.dados.columns if c not in ["status", "telefone"]]
            self.lbl_tags.configure(text=f"Variáveis encontradas: {', '.join(colunas_disponiveis)}")
            
            messagebox.showinfo("Sucesso", f"Planilha carregada!\n{len(self.contatos_carregados)} contatos higienizados.")
            self.log_status(f"Planilha carregada: {os.path.basename(arquivo)} | {len(self.contatos_carregados)} contatos prontos.")
        else:
            messagebox.showerror("Erro", f"Não foi possível ler o arquivo:\n{resultado}")
            self.log_status(f"Erro ao carregar planilha: {resultado}")

    def carregar_imagem(self):
        anexo_path = filedialog.askopenfilename(
            title="Selecionar Anexo (Imagem, PDF, Documentos...)",
            filetypes=[("Todos os arquivos", "*.*")]
        )
        if anexo_path:
            self.sender.set_anexo(anexo_path)
            nome_arq = os.path.basename(anexo_path)
            self.lbl_status_imagem.configure(text=f"📁 Anexo: {nome_arq}", text_color="#2ecc71")
            self.btn_imagem.configure(text="🔄 Trocar Anexo", fg_color="#27ae60")
            self.log_status(f"Arquivo anexado para disparo: {nome_arq}")
            self.radio_var.set("Texto + Imagem")
        else:
            self.sender.set_anexo(None)
            self.lbl_status_imagem.configure(text="Sem arquivo anexado", text_color="gray")
            self.btn_imagem.configure(text="📁 Anexar Qualquer Arquivo", fg_color="#34495e")
            self.log_status("Anexo removido do disparo.")
            self.radio_var.set("Texto")

    def iniciar_envio(self):
        if not self.contatos_carregados:
            messagebox.showwarning("Aviso", "Por favor, carregue uma planilha de contatos primeiro.")
            return
        if self.running or self.agendamento_ativo:
            messagebox.showinfo("Aviso", "O disparo ou agendamento já está em andamento.")
            return
        mensagem_base = self.txt_mensagem.get("1.0", "end").strip()
        tipo_envio = self.radio_var.get()
        if tipo_envio == "Texto + Imagem" and not self.sender.anexo_path:
            messagebox.showwarning("Aviso", "Selecione um arquivo de anexo primeiro, ou altere o Modo de Envio para 'Somente Texto'.")
            return
        if tipo_envio == "Texto" and not mensagem_base:
            messagebox.showwarning("Aviso", "Escreva a mensagem a ser enviada.")
            return
            
        try:
            linha_inicial = int(self.entry_linha_ini.get()) - 1
            quantidade_mensagens = int(self.entry_limite.get())
            if linha_inicial < 0 or quantidade_mensagens <= 0:
                raise ValueError()
        except ValueError:
            messagebox.showerror("Erro", "Insira valores numéricos válidos e maiores que zero.")
            return
            
        if self.chk_agendar.get() == 1:
            try:
                minutos = float(self.entry_timer_min.get())
                if minutos <= 0:
                    raise ValueError()
                segundos_totais = int(minutos * 60)
            except ValueError:
                messagebox.showerror("Erro", "Insira um número de minutos de agendamento válido e maior que zero.")
                return
                
            self.agendamento_ativo = True
            self.btn_iniciar.configure(state="disabled", fg_color="#f39c12")
            self.btn_excel.configure(state="disabled")
            self.entry_timer_min.configure(state="disabled")
            self.chk_agendar.configure(state="disabled")
            
            self.log_status(f"⏱️ Agendamento ativado: os disparos começarão em {minutos} minutos...")
            self._executar_contagem_regressiva(segundos_totais, mensagem_base, linha_inicial, quantidade_mensagens, tipo_envio)
        else:
            self._disparar_motor_envio(mensagem_base, linha_inicial, quantidade_mensagens, tipo_envio)

    def _executar_contagem_regressiva(self, segundos, msg, linha, qtd, tipo):
        if not self.agendamento_ativo:
            self._restaurar_ui_fim_envio()
            self.chk_agendar.configure(state="normal")
            self.entry_timer_min.configure(state="normal")
            return
            
        if segundos > 0:
            min_restantes = segundos // 60
            seg_restantes = segundos % 60
            tempo_formatado = f"{min_restantes:02d}:{seg_restantes:02d}"
            
            self.btn_iniciar.configure(text=f"⏱️ Início em {tempo_formatado}")
            self.progress_label.configure(text=f"⏱️ Aguardando Início Agendado... {tempo_formatado}")
            
            self.sim_chat_area.configure(state="normal")
            self.sim_chat_area.delete("0.0", "end")
            self.sim_chat_area.insert("0.0", f"⏱️ CONTAGEM REGRESSIVA ATIVA\n\nO sistema iniciará automaticamente os disparos em {tempo_formatado}...")
            self.sim_chat_area.configure(state="disabled")
            
            self.after(1000, lambda: self._executar_contagem_regressiva(segundos - 1, msg, linha, qtd, tipo))
        else:
            self.agendamento_ativo = False
            self.chk_agendar.configure(state="normal")
            self._disparar_motor_envio(msg, linha, qtd, tipo)

    def _disparar_motor_envio(self, mensagem_base, linha_inicial, quantidade_mensagens, tipo_envio):
        self.running = True
        self.progress.set(0)
        self.progress_label.configure(text="Progresso do Envio: 0%")
        self.btn_iniciar.configure(state="disabled", text="⚡ Enviando...", fg_color="#2ecc71")
        self.btn_excel.configure(state="disabled")
        self.sim_dot.configure(text_color="#2ecc71")
        
        thread = threading.Thread(
            target=self._processar_envio_thread,
            args=(mensagem_base, linha_inicial, quantidade_mensagens, tipo_envio),
            daemon=True
        )
        thread.start()

    def cancelar_envio(self):
        if self.agendamento_ativo:
            self.agendamento_ativo = False
            self.log_status("🛑 Agendamento cancelado pelo usuário.")
            self._restaurar_ui_fim_envio()
        elif self.running:
            self.running = False
            self.log_status("Solicitação de cancelamento enviada pelo usuário...")
            self.btn_cancelar.configure(state="disabled", text="Cancelando...")
        else:
            messagebox.showinfo("Aviso", "Nenhum disparo ou agendamento está ativo no momento.")

    def atualizar_simulador(self, status_info):
        self.sim_chat_area.configure(state="normal")
        self.sim_chat_area.delete("0.0", "end")
        
        nome = status_info["nome"]
        tel = status_info["telefone"]
        msg_texto = status_info.get("mensagem", "")
        status = status_info["status"]
        wait_time = status_info["jitter_wait"]
        
        agora = datetime.now().strftime("%H:%M")
        
        if status == "Enviado":
            txt_simulado = (
                f"💬 Conversa ativa com: {nome} ({tel})\n"
                f"--------------------------------------------------\n\n"
                f"👤 Nicolas [Digitando...] (Simulando atraso humano de {wait_time}s)\n\n"
                f"┌──────────────────────────────────────────────────┐\n"
                f"  🟢 Nicolas - Enviado às {agora}\n"
                f"  {msg_texto}\n"
                f"└──────────────────────────────────────────────────┘\n\n"
                f"✓ Mensagem colada e disparada com sucesso para {nome}!"
            )
        else:
            txt_simulado = (
                f"💬 Conversa ativa com: {nome} ({tel})\n"
                f"--------------------------------------------------\n\n"
                f"❌ FALHA NO ENVIO\n\n"
                f"Ocorreu um erro ao disparar para {nome}:\n"
                f"👉 {status}\n\n"
                f"Pulando para o próximo contato da lista..."
            )
            
        self.sim_chat_area.insert("0.0", txt_simulado)
        self.sim_chat_area.configure(state="disabled")

    def _processar_envio_thread(self, mensagem_base, linha_inicial, quantidade_mensagens, tipo_envio):
        total_a_enviar = min(quantidade_mensagens, len(self.contatos_carregados) - linha_inicial)
        if total_a_enviar <= 0:
            self.root_safe_update(lambda: messagebox.showerror("Erro", "Intervalo de linhas selecionado fora do tamanho da planilha."))
            self.running = False
            self._restaurar_ui_fim_envio()
            return
            
        wait_time = int(self.slider_delay.get())
        enviados_sucesso = 0
        falhas = 0
        self.stat_sucesso_val.set("0")
        self.stat_erro_val.set("0")
        self.stat_pendente_val.set(str(total_a_enviar))
        
        def update_callback(status_info):
            nonlocal enviados_sucesso, falhas
            idx = status_info["index"]
            status = status_info["status"]
            
            self.tree.item(str(idx), values=(idx + 1, status_info["nome"], status_info["telefone"], status))
            self.root_safe_update(lambda: self.atualizar_simulador(status_info))
            
            if status == "Enviado":
                enviados_sucesso += 1
                self.stat_sucesso_val.set(str(enviados_sucesso))
                self.log_status(f"✓ Sucesso: {status_info['nome']} ({status_info['telefone']}) | Atraso: {status_info['jitter_wait']}s")
            else:
                falhas += 1
                self.stat_erro_val.set(str(falhas))
                self.log_status(f"✗ Erro em {status_info['nome']}: {status}")
                
            pendentes = max(0, total_a_enviar - (enviados_sucesso + falhas))
            self.stat_pendente_val.set(str(pendentes))
            porcentagem = (enviados_sucesso + falhas) / total_a_enviar
            self.progress.set(porcentagem)
            self.progress_label.configure(text=f"Progresso do Envio: {int(porcentagem * 100)}%")
            self.update_idletasks()

        def stop_flag():
            return not self.running

        try:
            self.sender.enviar_mensagens(
                mensagem_base=mensagem_base,
                linha_inicial=linha_inicial,
                quantidade_mensagens=total_a_enviar,
                tipo_envio=tipo_envio,
                wait_time=wait_time,
                update_callback=update_callback,
                stop_flag=stop_flag
            )
            if self.running:
                self.log_status("🎉 Envio em lote finalizado com sucesso!")
                self.root_safe_update(lambda: messagebox.showinfo("Sucesso", "Envio finalizado com sucesso!"))
            else:
                self.log_status("🛑 Envio cancelado e interrompido pelo usuário.")
                self.root_safe_update(lambda: messagebox.showinfo("Interrompido", "O envio foi cancelado pelo usuário."))
        except Exception as e:
            self.log_status(f"✗ Erro Fatal no Loop de Envio: {e}")
            self.root_safe_update(lambda: messagebox.showerror("Erro Fatal", f"Ocorreu um erro inesperado:\n{e}"))
            
        self.running = False
        self.sim_dot.configure(text_color="#7f8c8d")
        self._restaurar_ui_fim_envio()

    def _restaurar_ui_fim_envio(self):
        self.btn_iniciar.configure(state="normal", text="🚀 Iniciar Disparos", fg_color="#2ecc71")
        self.btn_excel.configure(state="normal")
        self.btn_cancelar.configure(state="normal", text="🛑 Cancelar Envio")
        if self.chk_agendar.get() == 1:
            self.entry_timer_min.configure(state="normal")
        self.chk_agendar.configure(state="normal")

    def root_safe_update(self, func):
        self.after(0, func)

    def log_status(self, msg):
        horario = datetime.now().strftime("%H:%M:%S")
        self.txt_status.configure(state='normal')
        self.txt_status.insert("end", f"[{horario}] {msg}\n")
        self.txt_status.see("end")
        self.txt_status.configure(state='disabled')


if __name__ == "__main__":
    app = WhatsAppGUI()
    app.mainloop()
