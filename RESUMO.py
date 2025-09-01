#!/usr/bin/python3.11
import requests
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import sys
import time

MODELO = "gemma3:12b"
OLLAMA_URL = "http://10.120.120.7:11434/api/generate"

def extrair_conteudo_blog(url):
    """
    Extrai o conteúdo principal de um artigo de blog.
    """
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36")
    
    try:
        # Forma atualizada de inicializar o ChromeDriver
        driver = webdriver.Chrome(options=options)
        driver.get(url)
        
        # Dar tempo para a página carregar
        time.sleep(3)
        
        # Tentar vários seletores comuns para conteúdo de artigos
        seletores = [
            "article", 
            "main", 
            ".post-content", 
            ".article-content", 
            ".entry-content",
            "div.content",
            "div.post",
            "div.text"
        ]
        
        for seletor in seletores:
            try:
                conteudo = WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, seletor))
                ).text
                if len(conteudo) > 500:  # Garantir que pegou conteúdo suficiente
                    return conteudo
            except:
                continue
        
        # Se nenhum seletor específico funcionar, pegar o body inteiro
        return driver.find_element(By.TAG_NAME, "body").text
        
    except Exception as e:
        print(f"Erro ao extrair conteúdo: {str(e)}")
        return None
    finally:
        if 'driver' in locals():
            driver.quit()

def gerar_resumo(texto, model=MODELO):
    """
    Gera um resumo conciso do texto usando o Ollama.
    """
    if not texto or len(texto) < 100:
        return "Texto muito curto para resumir."
    
    prompt = f"""
    Por favor, gere um resumo conciso e informativo do seguinte artigo em português.
    O resumo deve conter os pontos principais em 3-5 frases claras.
    Mantenha a linguagem natural e preserve os termos técnicos importantes.
    
    Artigo:
    {texto[:15000]}  # Limita o tamanho para evitar sobrecarga
    """
    
    payload = {
        "model": model,
        "prompt": prompt,
        "max_tokens": 500,
        "temperature": 0.3,
        "stream": False
    }
    
    try:
        response = requests.post(OLLAMA_URL, json=payload, timeout=60)
        response.raise_for_status()
        return response.json().get("response", "Não foi possível gerar o resumo.")
    except Exception as e:
        print(f"Erro ao gerar resumo: {str(e)}")
        return None

def main():
    if len(sys.argv) != 2:
        print("Uso: RESUMO.py <URL_do_artigo>")
        sys.exit(1)
    
    url = sys.argv[1]
    print(f"Processando artigo: {url}")
    
    conteudo = extrair_conteudo_blog(url)
    if not conteudo:
        print("\nNão foi possível extrair o conteúdo. Tentando método alternativo...")
        try:
            # Tentativa alternativa com requests
            headers = {'User-Agent': 'Mozilla/5.0'}
            response = requests.get(url, headers=headers, timeout=10)
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(response.text, 'html.parser')
            conteudo = soup.get_text()
        except Exception as e:
            print(f"Falha no método alternativo: {str(e)}")
            sys.exit(1)
    
    print("\nConteúdo extraído. Gerando resumo...")
    
    resumo = gerar_resumo(conteudo)
    
    if resumo:
        print("\n=== RESUMO ===\n")
        print(resumo)
        print("\n=== TEXTO ORIGINAL (PRIMEIRAS LINHAS) ===")
        print("\n".join(conteudo.split("\n")[:5]) + "...")
    else:
        print("Falha ao gerar o resumo.")

if __name__ == "__main__":
    main()
