Este script implementa um assistente local com interface gráfica
utilizando Tkinter. Ele permite interagir com um modelo de IA da
OpenAI através de:

1. Texto digitado
2. Áudio gravado pelo microfone

FUNCIONALIDADES PRINCIPAIS

• Interface gráfica simples usando Tkinter
• Chat com histórico de mensagens
• Entrada de texto
• Gravação de áudio pelo microfone
• Transcrição de áudio com Whisper
• Geração de respostas com GPT
• Síntese de voz (Text-to-Speech)
• Atalho global de teclado para gravação (Ctrl + Alt)
• Modo "Always on top"
• Seleção de voz para resposta falada

PyAudio
Captura e reprodução de áudio

OpenAI API
• Whisper (transcrição)
• GPT (resposta)
• TTS (voz)

estrutura do codigo

Classe principal:
    ChatbotApp

Responsabilidades da classe:

Interface
    cria janela, botões, chat e inputs

Gravação de áudio
    start_recording()
    record()
    stop_recording()

Transcrição
    transcribe_audio()

IA / GPT
    get_response()

Síntese de voz
    speak_response()

Controle do chat
    display_message()
    send_message()

Encerramento seguro
    on_closing()
