import pdfplumber
import streamlit as st
import pandas as pd
from PyPDF2 import PdfReader, PdfWriter
from io import BytesIO
import os
import fitz  # PyMuPDF
import zipfile
import re
from collections import defaultdict

st.set_page_config(page_title="Formatar PDFs")
st.title("Formatar PDFs")

# -------------------------------
# 🔹 Seção 1: Remover páginas
# -------------------------------
st.markdown("---")
st.markdown("### Remover páginas do PDF")
st.markdown("Aqui serão removidas as últimas páginas do arquivo PDF. Selecione a quantidade de páginas que você deseja remover do final do documento.")

uploaded_pdf = st.file_uploader("Escolha um arquivo PDF", type="pdf", key="remover")

if uploaded_pdf:
    reader = PdfReader(uploaded_pdf)
    num_pages = len(reader.pages)
    st.write(f"O PDF tem **{num_pages} páginas**.")

    num_pages_to_remove = st.number_input("Quantas páginas deseja remover do final?", min_value=1, max_value=num_pages-1, step=1)

    nome_arquivo_final = st.text_input("Nome do arquivo final", value = uploaded_pdf.name)

    if st.button("Remover páginas do final"):
        if num_pages_to_remove >= num_pages:
            st.warning("Número de páginas a remover é maior que o total de páginas.")
        else:
            writer = PdfWriter()
            for i in range(num_pages - num_pages_to_remove):
                writer.add_page(reader.pages[i])
            
            output = BytesIO()
            writer.write(output)
            output.seek(0)

            st.success("PDF gerado com sucesso!")
            st.download_button(label="Baixar PDF final", data=output, file_name=nome_arquivo_final, mime="application/pdf")

# -------------------------------
# 🔹 Seção 2: Combinar arquivos PDFs
# -------------------------------
st.markdown("---")
st.markdown("### Combinar arquivos PDFs")

# ------------------------
# Combinador Genérico
st.markdown('<p style="font-size:24px;">Combinador Genérico</p>', unsafe_allow_html=True)


num_pdfs = st.number_input("Quantos PDFs deseja juntar?", min_value=2, step=1, key = "generico")

uploaded_files = []
for i in range(num_pdfs):
    uploaded_file = st.file_uploader(f"Escolha o arquivo PDF {i+1}", type="pdf", key=f"pdf_{i}")
    if uploaded_file:
        uploaded_files.append(uploaded_file)

if len(uploaded_files) == num_pdfs and num_pdfs > 0:
    base_name = uploaded_files[0].name.rsplit(".", 1)[0] # Usa o nome do primeiro arquivo como base, removendo .pdf se houver
    nome_arquivo_final = st.text_input("Como deseja nomear o arquivo final?", value=base_name + ".pdf")

    pdf_writer = PdfWriter()

    # Adiciona páginas de todos os PDFs enviados
    for pdf_file in uploaded_files:
        pdf_reader = PdfReader(pdf_file)
        for page in pdf_reader.pages:
            pdf_writer.add_page(page)

    output = BytesIO()
    pdf_writer.write(output)
    output.seek(0)

    st.success("Arquivos combinados com sucesso!")

    st.download_button(
        label="Baixar PDF combinado",
        data=output,
        file_name=nome_arquivo_final,
        mime="application/pdf"
    )

# ------------------------
# Combinar guias e comprovantes de Encargos e Tribustos

st.markdown("---")
st.markdown('<p style="font-size:24px;">Encargos e Tribustos</p>', unsafe_allow_html=True)
st.markdown("Combinar guias e comprovantes de Encargos e Tribustos")

imposto = st.selectbox(
    "A guia de qual imposto seja combinada?",
    ["GPS_INSS", "FGTS", "IRRF", "ICMS", "PIS_COFINS", "ISS", "IPI", "IRPJ_CSLL", "IRPJ", "CSLL", "DCTF"]
)

compet = st.text_input("Qual o período de competência? (ex: 02.2025)")
compet = compet.replace("/", ".").replace("-", ".").replace(" ", ".").strip()

num_pdfs = st.number_input("Quantos PDFs deseja juntar?", min_value=2, step=1, key = "encargos")

uploaded_files = []
if num_pdfs > 2:
    for i in range(num_pdfs):
        key_unico = f"pdf_{i}_de_{num_pdfs}"  # key única baseada em posição e total
        uploaded_file = st.file_uploader(f"Escolha o arquivo PDF {i+1}", type="pdf", key=key_unico)
        if uploaded_file:
            uploaded_files.append(uploaded_file)
else:
    if imposto == "DCTF":
        recibo = st.file_uploader("Escolha o arquivo do Recibo", type="pdf", key="recibo")
        resumo = st.file_uploader("Escolha o arquivo do Resumo", type="pdf", key="resumo")
        if recibo and resumo:
            uploaded_files.extend([recibo, resumo])
    else:
        guia = st.file_uploader("Escolha a guia do imposto", type="pdf", key="guia")
        comprovante = st.file_uploader("Escolha o comprovante", type="pdf", key="comprovante")
        if guia and comprovante:
            uploaded_files.extend([guia, comprovante])

if len(uploaded_files) == num_pdfs:
    pdf_writer = PdfWriter()

    for pdf_file in uploaded_files:
        pdf_reader = PdfReader(pdf_file)
        for page in pdf_reader.pages:
            pdf_writer.add_page(page)

    output = BytesIO()
    pdf_writer.write(output)
    output.seek(0)

    st.success("Arquivos combinados com sucesso!")
    
    base_name = f"{imposto}_{compet}"
    nome_arquivo_final = st.text_input("Como deseja nomear o arquivo final?", value=base_name + ".pdf")

    st.download_button(
        label="Baixar PDF combinado",
        data=output,
        file_name=nome_arquivo_final,
        mime="application/pdf"
    )


# -------------------------------
# 🔹 Seção 3: Separar PDFs
# -------------------------------
st.markdown("---")
st.markdown("### Separar e unir PDFs")
st.markdown("Faça upload dos arquivos completos e o app separará por página, unirá os arquivos com mesmo nome e fará o download.")

# ------------------------
# Separador Genérico

st.markdown('<p style="font-size:24px;">Separador Genérico</p>', unsafe_allow_html=True)

uploaded_file = st.file_uploader("Escolha o arquivo PDF que deseja separar", type="pdf")

if uploaded_file:
    pdf_reader = PdfReader(uploaded_file)
    total_paginas = len(pdf_reader.pages)
    st.info(f"Total de páginas: {total_paginas}")

    tipo_selecao = st.radio(
        "Como deseja separar o PDF?",
        ["Uma página por arquivo", "Escolher páginas específicas"]
    )

    arquivos_para_gerar = []

    # Pergunta se vai querer nomear os arquivos separados
    opcao = st.radio("Deseja nomear os arquivos separados?", ["Não, seguir com opção automática", "Sim"])

    if tipo_selecao == "Uma página por arquivo":
        for i in range(total_paginas):
            if opcao == "Sim":
                nome = st.text_input(f"Nome do arquivo para a página {i+1}", key=f"nome_pagina_{i}")
                if not nome:
                    nome = f"pagina_{i+1}"
            else:
                nome = f"pagina_{i+1}"

            arquivos_para_gerar.append({
                "nome": f"{nome}.pdf".replace("/", "-"),
                "paginas": [i]
            })

    else:
        entrada = st.text_input(
            "Informe os grupos de páginas (ex: 1-3, 4, 5-7)",
            placeholder="1-2, 5, 8-10"
        )

        if entrada:
            grupos = entrada.split(",")
            for idx, grupo in enumerate(grupos):
                grupo = grupo.strip()

                if opcao == "Sim":
                    nome = st.text_input(f"Nome do arquivo para o grupo '{grupo}'", key=f"nome_grupo_{idx}")
                    if not nome:
                        nome = f"grupo_{idx+1}"
                else:
                    nome = f"grupo_{idx+1}"

                try:
                    if "-" in grupo:
                        inicio, fim = map(int, grupo.split("-"))
                        paginas = list(range(inicio - 1, fim))
                    else:
                        paginas = [int(grupo.strip()) - 1]

                    arquivos_para_gerar.append({
                        "nome": f"{nome}.pdf".replace("/", "-"),
                        "paginas": paginas
                    })
                except Exception as e:
                    st.error(f"Erro ao processar o grupo '{grupo}': {e}")


    if arquivos_para_gerar:
        if st.button("Separar e gerar ZIP"):
            zip_buffer = BytesIO()
            with zipfile.ZipFile(zip_buffer, "w") as zip_file:
                for item in arquivos_para_gerar:
                    writer = PdfWriter()
                    for i in item["paginas"]:
                        if 0 <= i < total_paginas:
                            writer.add_page(pdf_reader.pages[i])
                    buffer = BytesIO()
                    writer.write(buffer)
                    zip_file.writestr(item["nome"], buffer.getvalue())

            zip_buffer.seek(0)
            st.success("Arquivos separados com sucesso!")
            
            arquivo = st.text_input(f"Nome da pasta zipada:", value = uploaded_file.name.replace(".pdf", ""), key="arquivo")
            st.download_button(
                label="Baixar ZIP com PDFs separados",
                data=zip_buffer,
                file_name= arquivo + ".zip",
                mime="application/zip"
            )

# ------------------------
# Recibo - Folha de Pagamento

st.markdown("---")
st.markdown('<p style="font-size:24px;">Recibo de pagamento - Folha</p>', unsafe_allow_html=True)

pdf_folha = st.file_uploader("PDF da Folha", type="pdf", key="folha")
pdf_unimed = st.file_uploader("PDF da Unimed", type="pdf", key="unimed")
pdf_ponto = st.file_uploader("PDF da Folha de Ponto", type="pdf", key="ponto")
mes_referencia = st.text_input("Mês de referência da folha e da Unimed (ex: 05/2025)")
mes_referencia = mes_referencia.replace(".", "/").replace("-", "/").replace(" ", "/").replace("_", "/").strip()

if pdf_folha and pdf_unimed and mes_referencia:
    st.markdown("---")
    st.markdown("### Processando arquivos...")

    # === UNIMED ===
    with fitz.open(stream=pdf_unimed.read(), filetype="pdf") as pdf_fitz_unimed:
        texto_paginas_unimed = [page.get_text() for page in pdf_fitz_unimed]

    # Montar uma lista com o nome (ou None) correspondente a cada página
    nomes_por_pagina_unimed = []
    for texto in texto_paginas_unimed:
        linhas = texto.splitlines()
        nome_encontrado = None
        for i, linha in enumerate(linhas):
            if linha.strip().startswith("0540") and i + 2 < len(linhas):
                if mes_referencia in linhas[i + 2]:
                    nome_encontrado = linhas[i + 1].strip()
                    break
        nomes_por_pagina_unimed.append(nome_encontrado)

    pdf_unimed.seek(0)
    reader_unimed = PdfReader(pdf_unimed)

    # Agrupamento das páginas por nome
    paginas_unimed_por_nome = defaultdict(list)
    for i, nome in enumerate(nomes_por_pagina_unimed):
        if nome:
            paginas_unimed_por_nome[nome].append(reader_unimed.pages[i])

    pdf_unimed.seek(0)
    total_paginas_unimed = len(fitz.open(stream=pdf_unimed.read(), filetype="pdf"))


    # === PONTO ===
    with fitz.open(stream=pdf_ponto.read(), filetype="pdf") as pdf_fitz_ponto:
        texto_paginas_ponto = [page.get_text() for page in pdf_fitz_ponto]

    # Montar uma lista com o nome (ou None) correspondente a cada página
    nomes_por_pagina_ponto = []
    for texto in texto_paginas_ponto:
        linhas = texto.splitlines()
        nome_encontrado = None
        for linha in linhas:
            if "Nome: " in linha:   # procura a linha que contém "Nome:"
                nome_encontrado = linha.split("Nome: ")[-1].strip()
                break
        nomes_por_pagina_ponto.append(nome_encontrado)

    pdf_ponto.seek(0)
    reader_ponto = PdfReader(pdf_ponto)

    # Agrupamento das páginas por nome
    paginas_ponto_por_nome = defaultdict(list)
    for i, nome in enumerate(nomes_por_pagina_ponto):
        if nome:
            paginas_ponto_por_nome[nome].append(reader_ponto.pages[i])
    
    pdf_ponto.seek(0)
    total_paginas_ponto = len(fitz.open(stream=pdf_ponto.read(), filetype="pdf"))
    

    # === FOLHA ===
    with fitz.open(stream=pdf_folha.read(), filetype="pdf") as pdf_fitz_folha:
        total_paginas_folha = len(pdf_fitz_folha)

        padrao_nome = re.compile(
            r"^((?:\d{4})|(?:(?:100|101|111)\d+))\s+([A-ZÁÉÍÓÚÂÊÔÃÕÇ ]+)\s*$",
            re.MULTILINE
        )

        nomes_folha_por_pagina = []

        for page in pdf_fitz_folha:
            texto_pag = page.get_text()

            # pega só o PRIMEIRO match da página
            match = padrao_nome.search(texto_pag)
            if match:
                nome = match.group(2).strip()
            else:
                nome = None   # ou você pode já lançar erro aqui, se for obrigatório

            nomes_folha_por_pagina.append(nome)

    pdf_folha.seek(0)
    reader_folha = PdfReader(pdf_folha)

    # conferência: 1 nome (ou None) por página
    if len(nomes_folha_por_pagina) != total_paginas_folha:
        st.error(
            f"Número de nomes ({len(nomes_folha_por_pagina)}) "
            f"não bate com o total de páginas da folha ({total_paginas_folha})."
        )
    elif any(n is None for n in nomes_folha_por_pagina):
        paginas_sem_nome = [i+1 for i, n in enumerate(nomes_folha_por_pagina) if n is None]
        st.error(f"Não foi possível identificar o nome em {len(paginas_sem_nome)} página(s): {paginas_sem_nome}")
    else:
        st.success("Os nomes dos colaboradores foram identificados.")
        st.markdown(
            f"""Confira se a quantidade de páginas de cada arquivo coincide com o encontrado. <br>
            Folha ou vale: {total_paginas_folha} páginas  |  Unimed: {total_paginas_unimed} páginas  |  Folha de Ponto: {total_paginas_ponto} páginas <br>
            Folha ou vale: {len(nomes_folha_por_pagina)} nomes  |  Unimed: {len(paginas_unimed_por_nome)} nomes  |  Folha de Ponto: {len(paginas_ponto_por_nome)} nomes""",
            unsafe_allow_html=True
        )

        if st.button("Gerar PDFs combinados e baixar ZIP"):
            zip_buffer = BytesIO()

            with zipfile.ZipFile(zip_buffer, "w") as zip_file:
                for i, nome_folha in enumerate(nomes_folha_por_pagina):
                    writer = PdfWriter()

                    # Adiciona a página da folha
                    writer.add_page(reader_folha.pages[i])

                    # Adiciona páginas do Ponto (se houverem)
                    paginas_ponto = paginas_ponto_por_nome.get(nome_folha)
                    if paginas_ponto:
                        for pagina in paginas_ponto:
                            writer.add_page(pagina)
                    
                    # Adiciona páginas da Unimed (se houverem)
                    paginas_unimed = paginas_unimed_por_nome.get(nome_folha)
                    if paginas_unimed:
                        for pagina in paginas_unimed:
                            writer.add_page(pagina)

                    nome_final = f"{nome_folha} - Folha.pdf".replace("/", "-")
                    buffer = BytesIO()
                    writer.write(buffer)
                    zip_file.writestr(nome_final, buffer.getvalue())

            zip_buffer.seek(0)
            st.success("Arquivos combinados com sucesso!")
            
            mes_referencia = mes_referencia.replace("/", ".")
            st.download_button(
                label="Baixar ZIP com PDFs combinados",
                data=zip_buffer,
                file_name=f"Recibos de pagamento - Folha {mes_referencia}.zip",
                mime="application/zip"
            )


# ------------------------
# Recibo de pagamento - Outros

st.markdown("---")
st.markdown('<p style="font-size:24px;">Recibo de pagamento - Outros</p>', unsafe_allow_html=True)

uploaded_file = st.file_uploader("Faça o upload do PDF", type="pdf")
mes_referencia = st.text_input("Mês de referência (ex: 05.2025)")
mes_referencia = mes_referencia.replace("/", ".").replace("-", ".").replace(" ", ".").replace("_", ".").strip()

col1, col2 = st.columns([1, 2])
with col1:
    opcao = st.radio(
        "Qual documento deseja separar?",
        ["Vale", "Prêmio", "13° salário", "Outro"],
        key="status"
    )
with col2:
    customizado = st.text_input("Se 'Outro', escreva aqui:", key="custom_status")
documento = customizado.strip() if opcao == "Outro" else opcao
st.write("Documento selecionado:", documento)

if uploaded_file is not None:
    # Etapa 1: Extrair nomes do texto
    with fitz.open(stream=uploaded_file.read(), filetype="pdf") as pdf_fitz:
        texto = "\n".join(page.get_text() for page in pdf_fitz)
        total_paginas = len(pdf_fitz)

    # Regex para nomes que comecem com 100.xxx ou 111.xxx
    padrao = re.compile(r"^((?:\d{4})|(?:(?:100|101|111)\d+))\s+([A-ZÁÉÍÓÚÂÊÔÃÕÇ ]+)\s*$", re.MULTILINE)
    nomes_extraidos = [match[1].strip() for match in padrao.findall(texto)]
    nomes_unicos = sorted(set(nomes_extraidos))

    # Validação: número de nomes == número de páginas
    if len(nomes_unicos) < total_paginas:
        st.error(f"O PDF tem {total_paginas} páginas, mas só {len(nomes_unicos)} nomes foram encontrados.")
        st.info("Verifique se há nomes repetidos ou páginas sem nomes válidos.")
    else:
        st.success(f"Foram encontrados {len(nomes_unicos)} nomes.")

        if st.button("Separar e baixar páginas individualmente"):
            uploaded_file.seek(0)
            reader = PdfReader(uploaded_file)
            zip_buffer = BytesIO()

            with zipfile.ZipFile(zip_buffer, "w") as zip_file:
                for i, page in enumerate(reader.pages):
                    writer = PdfWriter()
                    writer.add_page(page)

                    nome_limpo = nomes_unicos[i].replace("/", "-")  # evitar problemas em nomes de arquivo
                    nome_arquivo = f"{nome_limpo} - {documento}.pdf"

                    temp_pdf = BytesIO()
                    writer.write(temp_pdf)
                    zip_file.writestr(nome_arquivo, temp_pdf.getvalue())

            st.success("Arquivos gerados com sucesso!")

            st.download_button(
                label="Baixar arquivos zipados",
                data=zip_buffer.getvalue(),
                file_name=f"Recibos de pagamento - {documento} {mes_referencia}.zip",
                mime="application/zip"
            )



# ------------------------
# Informes de Rendimento

st.markdown("---")
st.markdown('<p style="font-size:24px;">Informes de rendimento</p>', unsafe_allow_html=True)

uploaded_file = st.file_uploader("Faça o upload do PDF - Informe de rendimentos", type="pdf")
ano_referencia = st.text_input("Ano de referência (ex: 2025)").strip()
documento = f"Informe de rendimentos {ano_referencia}"

if uploaded_file is not None:
    uploaded_file.seek(0)

    # Regex para CPF + nome
    padrao = re.compile(
        r"^(\d{3}\.\d{3}\.\d{3}-\d{2}|\d{11})\s+([A-ZÁÉÍÓÚÂÊÔÃÕÇ ]+)\s*$",
        re.MULTILINE)

    nomes_paginas = []

    # Etapa 1: Extrair o nome de cada página individualmente
    with fitz.open(stream=uploaded_file.read(), filetype="pdf") as pdf_fitz:
        total_paginas = len(pdf_fitz)

        for page in pdf_fitz:
            texto_pagina = page.get_text()

            match = padrao.search(texto_pagina)
            if match:
                nome = match.group(2).strip()
                nomes_paginas.append(nome)
            else:
                nomes_paginas.append(None)

    if len(nomes_paginas) != total_paginas:
        st.error(f"Foram processadas {len(nomes_paginas)} páginas, mas o PDF tem {total_paginas}.")
    else:
        grupos_paginas = []
        nome_atual = None

        for i, nome in enumerate(nomes_paginas):
            if nome:  
                # encontrou um nome novo → começa novo grupo
                nome_atual = nome
                grupos_paginas.append({
                    "nome": nome_atual,
                    "paginas": [i]
                })
            else:
                # não encontrou nome → junta com o grupo anterior
                if grupos_paginas:
                    grupos_paginas[-1]["paginas"].append(i)
                else:
                    # caso a primeira página já venha sem nome
                    grupos_paginas.append({
                        "nome": f"SEM_NOME_PAGINA_{i+1}",
                        "paginas": [i]
                    })

    st.success(f"Foram montados {len(grupos_paginas)} arquivo(s) para exportação.")

    if st.button("Separar e baixar PDFs"):
        uploaded_file.seek(0)
        reader = PdfReader(uploaded_file)
        zip_buffer = BytesIO()

        with zipfile.ZipFile(zip_buffer, "w") as zip_file:
            for grupo in grupos_paginas:
                writer = PdfWriter()

                for idx_pagina in grupo["paginas"]:
                    writer.add_page(reader.pages[idx_pagina])

                nome_limpo = grupo["nome"].replace("/", "-")
                nome_arquivo = f"{nome_limpo} - {documento}.pdf"

                temp_pdf = BytesIO()
                writer.write(temp_pdf)
                zip_file.writestr(nome_arquivo, temp_pdf.getvalue())

        zip_buffer.seek(0)

        st.success("Arquivos gerados com sucesso!")
        st.download_button(
            label="Baixar ZIP",
            data=zip_buffer,
            file_name=f"{documento}_separado.zip",
            mime="application/zip"
        )