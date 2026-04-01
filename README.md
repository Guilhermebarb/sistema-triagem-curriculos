# 📄 Sistema de Gestão e Triagem de Currículos

Um sistema web completo desenvolvido para otimizar o fluxo de recrutamento. Ele permite o upload em lote de currículos em PDF, processa os arquivos para extrair todo o texto interno e organiza tudo em um banco de dados inteligente, permitindo buscas instantâneas por palavras-chave.

## 🚀 Funcionalidades

- **Upload em Lote:** Arraste e solte múltiplos PDFs simultaneamente.
- **Extração de Texto (OCR/PDF Parsing):** Lê e salva o conteúdo interno dos currículos.
- **Motor de Busca Avançado:** Filtre candidatos por setor, data ou palavras-chave (ex: "Excel", "NR10", "Python").
- **Highlight de Palavras-Chave:** O painel exibe exatamente o trecho do documento onde a palavra buscada foi encontrada.
- **Visualizador Integrado Lado a Lado:** Veja os dados da pessoa, o texto completo extraído e abra o PDF original em uma nova aba com apenas um clique, sem precisar baixar o arquivo.
- **Controle de Acesso:** Painel administrativo protegido por login para gerenciamento de setores e usuários.

## 🛠️ Tecnologias Utilizadas

- **Backend:** Python 3, Flask
- **Banco de Dados:** SQLite3
- **Processamento de PDF:** PyMuPDF (`fitz`)
- **Frontend:** HTML5, CSS3, JavaScript Vanilla
- **Design/UI:** CSS Customizado e Phosphor Icons

## ⚙️ Como executar o projeto localmente

1. Clone este repositório:
   ```bash
   git clone [https://github.com/SEU_USUARIO/sistema-triagem-curriculos.git](https://github.com/SEU_USUARIO/sistema-triagem-curriculos.git)