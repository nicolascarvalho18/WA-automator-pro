import pandas as pd
import pywhatkit as kit
import os
import time
import pyautogui
import logging
import subprocess
import pyperclip
import random
import re

class WhatsAppSender:
    """
    Classe responsável por carregar contatos, validar dados e enviar mensagens via WhatsApp.
    Otimizada com Spintax, Jitter Anti-Ban, Clipboard robusto e suporte a anexos universais.
    """
    def __init__(self, anexo_path=None):
        self.dados = None
        self.anexo_path = anexo_path
        self.ultimo_contato = None
        pyautogui.FAILSAFE = True
        pyautogui.PAUSE = 0.5
        logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

    def carregar_arquivo(self, arquivo):
        """
        Carrega e valida o arquivo Excel de contatos.
        Retorna (True, dados_dict) em caso de sucesso, (False, erro_msg) caso contrário.
        """
        try:
            df = pd.read_excel(arquivo, dtype=str)
            df.columns = df.columns.str.strip()
            
            coluna_nome = self._encontrar_coluna(df, ['nome', 'name', 'contato'])
            coluna_telefone = self._encontrar_coluna(df, ['telefone', 'phone', 'celular', 'número', 'numero'])
            
            if coluna_nome is None or coluna_telefone is None:
                raise ValueError("A planilha precisa ter pelo menos uma coluna com o nome do contato e outra com o telefone.")
            
            df.rename(columns={coluna_nome: 'nome', coluna_telefone: 'telefone'}, inplace=True)
            df = df.dropna(subset=["telefone", "nome"])
            
            # Higienizador Inteligente de Telefones com relatórios em log
            dados_higienizados = []
            for idx, row in df.iterrows():
                nome = str(row.get(coluna_nome, "")).strip()
                tel_original = str(row.get(coluna_telefone, "")).strip()
                
                # Mantém apenas os dígitos
                tel_digitos = re.sub(r"[^\d]", "", tel_original)
                tel_digitos = tel_digitos.lstrip("0") # Remove zeros à esquerda
                
                # Se tiver apenas 10 ou 11 dígitos, significa que falta o DDI (55)
                if len(tel_digitos) in [10, 11]:
                    tel_higienizado = f"+55{tel_digitos}"
                else:
                    # Se já tiver o DDI ou for outro formato, garante apenas o prefixo "+"
                    if not tel_digitos.startswith("55") and len(tel_digitos) < 10:
                        # Fallback seguro para número muito curto
                        tel_higienizado = f"+55{tel_digitos}"
                    else:
                        tel_higienizado = f"+{tel_digitos}"
                
                # Cria a nova linha higienizada
                nova_linha = row.copy()
                nova_linha['nome'] = nome
                nova_linha['telefone'] = tel_higienizado
                nova_linha['status'] = "Pendente"
                dados_higienizados.append(nova_linha)
                
                logging.info(f"[Higienizador] Contato: {nome} | Original: {tel_original} -> Higienizado: {tel_higienizado}")
            
            # Reconstrói o DataFrame limpo
            self.dados = pd.DataFrame(dados_higienizados)
            logging.info(f"Planilha higienizada com sucesso. {len(self.dados)} contatos prontos.")
            return True, self.dados.to_dict(orient='records')
        except Exception as e:
            logging.error(f"Erro ao carregar e higienizar planilha: {e}")
            return False, str(e)

    def _encontrar_coluna(self, df, palavras_chave):
        for coluna in df.columns:
            if any(palavra.lower() in coluna.lower() for palavra in palavras_chave):
                return coluna
        return None

    def set_anexo(self, anexo_path):
        """
        Define o caminho do anexo (imagem, PDF, Word, etc). Se None, remove o anexo.
        """
        if anexo_path and os.path.exists(anexo_path):
            self.anexo_path = anexo_path
            logging.info(f"Anexo definido: {anexo_path}")
            return True
        else:
            self.anexo_path = None
            logging.info("Anexo removido ou não encontrado.")
            return False

    def resolver_spintax(self, texto):
        """
        Resolve blocos de Spintax como {Olá|Oi|Tudo bem?} escolhendo um aleatoriamente.
        Ignora chaves que não contêm o pipe '|' para manter os placeholders como {nome} intactos.
        """
        if not texto:
            return ""
        # Regex captura apenas chaves contendo ao menos uma barra vertical '|'
        pattern = r'\{([^{}]+?\|[^{}]+?)\}'
        while re.search(pattern, texto):
            texto = re.sub(pattern, lambda m: random.choice(m.group(1).split('|')), texto)
        return texto

    def exportar_relatorio(self, caminho_salvar):
        """
        Exporta a planilha atualizada com os status do envio como um arquivo Excel.
        """
        if self.dados is None:
            return False, "Nenhum dado carregado para exportar."
        try:
            self.dados.to_excel(caminho_salvar, index=False)
            logging.info(f"Relatório exportado em {caminho_salvar}")
            return True, "Relatório exportado com sucesso!"
        except Exception as e:
            logging.error(f"Erro ao exportar relatório: {e}")
            return False, str(e)

    def enviar_mensagens(self, mensagem_base, linha_inicial, quantidade_mensagens, tipo_envio="Texto", wait_time=15, update_callback=None, stop_flag=None):
        """
        Envia mensagens para os contatos carregados usando Jitter Anti-ban e Clipboard.
        """
        if self.dados is None:
            raise ValueError("Nenhum dado carregado. Por favor, carregue uma planilha primeiro.")
        
        limite_superior = min(linha_inicial + quantidade_mensagens, len(self.dados))
        
        for index in range(linha_inicial, limite_superior):
            if stop_flag and stop_flag():
                logging.info("Envio interrompido pelo usuário.")
                break
                
            row = self.dados.iloc[index]
            numero = row["telefone"]
            nome = row["nome"]
            
            # 1. Resolve o Spintax primeiro para garantir textos diferentes
            mensagem = self.resolver_spintax(mensagem_base)
            
            # 2. Substitui os campos {coluna} normais
            for col in self.dados.columns:
                if col != "status":
                    valor = str(row[col]) if pd.notnull(row[col]) else ""
                    mensagem = mensagem.replace(f"{{{col}}}", valor)
                    mensagem = mensagem.replace(f"{{{col.upper()}}}", valor)
            
            # 3. Calcula o Jitter Inteligente (+/- 3 segundos de flutuação)
            jitter = random.randint(-3, 3)
            tempo_espera_real = max(5, wait_time + jitter)
            
            try:
                logging.info(f"Envio para {nome} ({numero}) via '{tipo_envio}' com atraso de {tempo_espera_real}s...")
                
                # MODO 1: Envio de Anexo + Legenda
                if tipo_envio == "Texto + Imagem" and self.anexo_path:
                    # 1. Abre a conversa vazia
                    kit.sendwhatmsg_instantly(numero, message="", wait_time=tempo_espera_real, tab_close=False)
                    time.sleep(5)
                    
                    # 2. Copia o anexo para o clipboard do Windows usando PowerShell (nativo e robusto)
                    caminho_absoluto = os.path.abspath(self.anexo_path)
                    cmd = f'powershell -NoProfile -Command "Set-Clipboard -Path \'{caminho_absoluto}\'"'
                    subprocess.run(cmd, shell=True)
                    time.sleep(1)
                    
                    # 3. Cola o anexo no chat
                    pyautogui.hotkey('ctrl', 'v')
                    time.sleep(3)
                    
                    # 4. Cola a legenda se houver texto
                    if mensagem:
                        pyperclip.copy(mensagem)
                        time.sleep(0.5)
                        pyautogui.hotkey('ctrl', 'v')
                        time.sleep(1.5)
                        
                    # 5. Envia
                    pyautogui.press('enter')
                    time.sleep(4)
                    
                # MODO 2: Somente Texto
                else:
                    # Copia o texto para o clipboard para evitar falhas em caracteres especiais
                    pyperclip.copy(mensagem)
                    
                    # Abre a conversa vazia no navegador
                    kit.sendwhatmsg_instantly(numero, message="", wait_time=tempo_espera_real, tab_close=False)
                    time.sleep(4)
                    
                    # Cola o texto no chat e envia
                    pyautogui.hotkey('ctrl', 'v')
                    time.sleep(1)
                    pyautogui.press('enter')
                    time.sleep(3)
                
                # Fecha a aba de forma segura
                pyautogui.hotkey('ctrl', 'w')
                time.sleep(1)
                
                self.dados.at[index, "status"] = "Enviado"
                status_info = {
                    "nome": nome, "telefone": numero, "linha": index + 1, 
                    "status": "Enviado", "index": index, "jitter_wait": tempo_espera_real,
                    "mensagem": mensagem
                }
                
                if update_callback:
                    update_callback(status_info)
                    
            except Exception as e:
                error_msg = str(e)
                logging.error(f"Erro ao enviar para {nome} ({numero}): {error_msg}")
                
                self.dados.at[index, "status"] = "Erro"
                status_info = {
                    "nome": nome, "telefone": numero, "linha": index + 1, 
                    "status": f"Erro: {error_msg}", "index": index, "jitter_wait": tempo_espera_real,
                    "mensagem": mensagem if 'mensagem' in locals() else mensagem_base
                }
                
                if update_callback:
                    update_callback(status_info)
                
                continue