document.addEventListener('DOMContentLoaded', () => {
    // =========================================================
    // PARTE 1: Inicialização e Carregamento de Setores
    // =========================================================
    const dropZone = document.getElementById('drop-zone');
    const fileInput = document.getElementById('file-input');
    const setorUpload = document.getElementById('setor-upload');
    const setorBusca = document.getElementById('setor-busca');
    const uploadBtn = document.getElementById('btn-processar');
    const btnBuscar = document.getElementById('btn-buscar');

    let arquivosSelecionados = [];

    async function carregarSetoresNoDashboard() {
        try {
            const response = await fetch('/api/setores');
            const setores = await response.json();

            setorUpload.innerHTML = '<option value="" disabled selected>Escolha o setor de destino...</option>';
            setorBusca.innerHTML = '<option value="todos">Todos os Setores</option>';

            setores.forEach(setor => {
                const optUpload = document.createElement('option');
                optUpload.value = setor.slug;
                optUpload.textContent = setor.nome;
                setorUpload.appendChild(optUpload);

                const optBusca = document.createElement('option');
                optBusca.value = setor.slug;
                optBusca.textContent = setor.nome;
                setorBusca.appendChild(optBusca);
            });
        } catch (error) {
            console.error('Erro ao carregar setores:', error);
        }
    }
    carregarSetoresNoDashboard();

    // =========================================================
    // PARTE 2: Lógica de Upload de PDFs
    // =========================================================
    function processarArquivos(files) {
        arquivosSelecionados = Array.from(files);
        const qtd = arquivosSelecionados.length;
        dropZone.querySelector('p').innerHTML = `<strong>${qtd} currículo(s)</strong> pronto(s) para envio.`;
    }

    dropZone.addEventListener('dragover', (e) => { e.preventDefault(); dropZone.style.borderColor = '#3b82f6'; dropZone.style.backgroundColor = '#eff6ff'; });
    dropZone.addEventListener('dragleave', (e) => { e.preventDefault(); dropZone.style.borderColor = '#cbd5e1'; dropZone.style.backgroundColor = '#f8fafc'; });
    dropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropZone.style.borderColor = '#cbd5e1';
        dropZone.style.backgroundColor = '#f8fafc';
        if (e.dataTransfer.files.length > 0) processarArquivos(e.dataTransfer.files);
    });
    dropZone.addEventListener('click', () => fileInput.click());
    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) processarArquivos(e.target.files);
    });

    uploadBtn.addEventListener('click', async () => {
        if (arquivosSelecionados.length === 0) {
            alert('Por favor, selecione ao menos um currículo (PDF).');
            return;
        }
        if (!setorUpload.value) {
            alert('Por favor, selecione o setor de destino.');
            return;
        }

        const textoOriginal = uploadBtn.innerText;
        uploadBtn.innerText = 'Enviando e extraindo texto...';
        uploadBtn.disabled = true;

        const formData = new FormData();
        arquivosSelecionados.forEach(file => {
            formData.append('arquivos', file);
        });
        formData.append('setor', setorUpload.value);

        try {
            const response = await fetch('/api/upload', { method: 'POST', body: formData });
            const result = await response.json();

            if (response.ok) {
                alert(`Sucesso! ${result.quantidade} currículo(s) processados e salvos.`);
                arquivosSelecionados = [];
                setorUpload.value = '';
                dropZone.querySelector('p').innerHTML = 'Arraste os PDFs aqui ou <strong>clique</strong>';
                btnBuscar.click(); // Atualiza a lista na hora
            } else {
                alert(`Erro: ${result.erro}`);
            }
        } catch (error) {
            alert('Falha na comunicação com o servidor.');
        } finally {
            uploadBtn.innerText = textoOriginal;
            uploadBtn.disabled = false;
        }
    });

    // =========================================================
    // PARTE 3: Busca e Painel de Detalhes (Completo)
    // =========================================================
    const dataBusca = document.getElementById('data-busca');
    const palavraChave = document.getElementById('palavra-chave');
    const listaResultados = document.getElementById('lista-resultados');

    btnBuscar.addEventListener('click', async () => {
        const textoOriginal = btnBuscar.innerText;
        btnBuscar.innerText = 'Buscando...';
        btnBuscar.disabled = true;
        listaResultados.innerHTML = '<p style="text-align: center; color: #94a3b8; margin-top: 20px;">Procurando na base...</p>';

        try {
            const params = new URLSearchParams();
            if (setorBusca.value && setorBusca.value !== 'todos') params.append('setor', setorBusca.value);
            if (dataBusca.value) params.append('data', dataBusca.value);
            if (palavraChave.value.trim()) params.append('keyword', palavraChave.value.trim());

            const response = await fetch(`/api/buscar?${params.toString()}`);
            const resultados = await response.json();

            listaResultados.innerHTML = '';

            const painelVazio = document.getElementById('detalhes-vazio');
            const painelConteudo = document.getElementById('detalhes-conteudo');

            if (resultados.length === 0) {
                listaResultados.innerHTML = '<p style="text-align: center; color: #94a3b8; margin-top: 20px;">Nenhum candidato encontrado com estes filtros.</p>';
                if (painelVazio) painelVazio.style.display = 'block';
                if (painelConteudo) painelConteudo.style.display = 'none';
                return;
            }

            resultados.forEach((candidato, index) => {
                const card = document.createElement('div');
                card.className = 'resume-card';
                const nomeLimpo = candidato.nome_arquivo.replace('.pdf', '');

                let trechoHtml = '';
                if (candidato.snippet && candidato.snippet !== 'Sem trecho destacado') {
                    trechoHtml = `<div class="snippet">"...${candidato.snippet}..."</div>`;
                }

                card.innerHTML = `
                    <div class="title"><i class="ph ph-file-pdf text-primary" style="font-size: 1.2rem;"></i> ${nomeLimpo}</div>
                    <div class="meta">Setor: <strong>${candidato.setor.charAt(0).toUpperCase() + candidato.setor.slice(1)}</strong> | ${candidato.data_upload}</div>
                    ${trechoHtml}
                `;

                // TUDO QUE ACONTECE AO CLICAR FICA AQUI DENTRO
                card.addEventListener('click', () => {
                    document.querySelectorAll('.resume-card').forEach(c => c.classList.remove('active'));
                    card.classList.add('active');

                    if (painelVazio) painelVazio.style.display = 'none';
                    if (painelConteudo) painelConteudo.style.display = 'block';

                    // 1. Dados Básicos
                    document.getElementById('detalhe-nome').innerText = nomeLimpo;
                    document.getElementById('detalhe-setor').innerText = candidato.setor.toUpperCase();
                    document.getElementById('detalhe-data').innerText = candidato.data_upload;

                    // 2. Trecho Encontrado (Snippet)
                    const txtDetalhe = document.getElementById('detalhe-texto');
                    if (candidato.snippet && candidato.snippet !== 'Sem trecho destacado') {
                        txtDetalhe.innerHTML = `<strong>A palavra-chave foi encontrada neste contexto:</strong><br><br>...${candidato.snippet}...`;
                    } else {
                        txtDetalhe.innerHTML = '<span style="color: #94a3b8;">Nenhuma palavra-chave específica foi buscada.</span>';
                    }

                    // 3. Texto Completo do Currículo
                    const txtCompleto = document.getElementById('detalhe-texto-completo');
                    if (txtCompleto) txtCompleto.textContent = candidato.texto_completo;

                    // 4 e 5. Caminho Direto (Foge do Gerenciador de Downloads)
                    const caminhoCorrigido = candidato.caminho.replace(/\\/g, '/');

                    // Configura o botão de Nova Aba
                    document.getElementById('btn-abrir-pdf').href = `/ver_pdf/${candidato.id}`;

                    // Configura o Iframe (Painel) para ler direto da pasta, igual antes!
                    const previewFrame = document.getElementById('pdf-preview-frame');
                    //if (previewFrame) {
                    previewFrame.src = `/${caminhoCorrigido}`;

                    // 6. Botão de Excluir
                    const btnExcluir = document.getElementById('btn-excluir-pdf');
                    btnExcluir.replaceWith(btnExcluir.cloneNode(true));

                    document.getElementById('btn-excluir-pdf').addEventListener('click', async () => {
                        if (confirm(`Atenção: Tem certeza que deseja excluir o currículo de ${nomeLimpo}? Essa ação não pode ser desfeita.`)) {
                            try {
                                const response = await fetch('/api/excluir_curriculo', {
                                    method: 'POST',
                                    headers: { 'Content-Type': 'application/json' },
                                    body: JSON.stringify({ caminho: candidato.caminho })
                                });

                                if (response.ok) {
                                    alert('Excluído com sucesso!');
                                    if (painelConteudo) painelConteudo.style.display = 'none';
                                    if (painelVazio) painelVazio.style.display = 'block';
                                    btnBuscar.click(); // Atualiza a lista
                                }
                            } catch (error) {
                                alert('Erro ao excluir o currículo.');
                            }
                        }
                    });
                });

                listaResultados.appendChild(card);

            });

        } catch (error) {
            console.error('Erro de busca:', error);
            listaResultados.innerHTML = '<p style="color: red; text-align: center; margin-top: 20px;">Erro de conexão com o banco de dados.</p>';
        } finally {
            btnBuscar.innerText = textoOriginal;
            btnBuscar.disabled = false;
        }
    });

    // Puxa a lista sozinho ao abrir a tela
    btnBuscar.click();
}); // FIM DO ARQUIVO SCRIPT.JS