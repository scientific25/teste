# Resumidor Científico AI

Aplicativo desktop (Qt/PySide6) para resumir artigos científicos em PDF, TXT ou DOCX usando a API da OpenAI com o modelo **gpt-5.2**. Todo o conteúdo da interface e mensagens está em português do Brasil.

## Pré-requisitos (Ubuntu 22.04+)

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip build-essential libgl1
```

> `libgl1` é necessário para o Qt.

## Instalação (venv)

```bash
cd resumidor_cientifico_ai
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

## Configurar OPENAI_API_KEY

```bash
export OPENAI_API_KEY="SUA_CHAVE_AQUI"
```

> **Nunca** salve sua chave no código ou em arquivos do projeto.

## Como executar

```bash
python -m src.app
```

## Empacotar para Ubuntu (PyInstaller)

```bash
source .venv/bin/activate
pip install pyinstaller
pyinstaller --noconfirm --windowed --name "ResumidorCientificoAI" src/app.py
```

O executável será gerado em `dist/ResumidorCientificoAI/`.

## Decisões de projeto

- **UI nativa com PySide6**: garante desktop de verdade, sem webview.
- **Processamento assíncrono**: QThreadPool + QRunnable para não travar a interface.
- **Cache por hash**: evita reprocessar os mesmos textos e opções.
- **Separação de camadas**: extração, IA, cache e UI em módulos distintos.
- **Esforço de raciocínio configurável**: permite ajustar `reasoning_effort` com padrão `medium` e opção de alta fidelidade.

## Melhorias futuras

- OCR para PDFs imagem.
- Destacar trechos relevantes no texto original.
- Geração de referências/citações formatadas.
- RAG local para cruzar múltiplos artigos.
