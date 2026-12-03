# Lumina: controle financeiro para pequenos negócios

Sistema web de controle financeiro pensado para o computador e celular, criado para substituir o caderno de um studio de perfuração corporal e oferecido a outros pequenos negócios de serviço. Este documento explica, passo a passo, como o site foi construído.

## Sumário

1. [Visão geral](#1-visão-geral)
2. [Como rodar no seu computador](#2-como-rodar-no-seu-computador)
3. [Requisitos do professor e onde estão no site](#3-requisitos-do-professor-e-onde-estão-no-site)

---

## 1. Visão geral

**O problema.** Um studio de perfuração corporal controlava as finanças em um caderno. Isso trazia três dificuldades:

- anotações feitas só quando dava, com imprecisão;
- dificuldade de saber quanto entrou, quanto saiu e qual o lucro;
- pouca visibilidade sobre quais serviços dão mais retorno.

**A solução.** O Lumina permite lançar entradas e saídas ao fim do dia, pelo celular, e mostra o resumo do dia e do mês, os lançamentos com busca e filtros e o ranking de serviços que mais rendem.

**O site tem duas partes:**

| Parte | O que é | Quem usa |
|---|---|---|
| Área pública | Página inicial que apresenta o sistema (carrossel de telas, recursos, contato) e a página de login | Qualquer visitante |
| Área logada | Resumo financeiro, lançamentos e novo lançamento | Quem fez login (ou a conta de demonstração) |

**Em todas as páginas** existem o painel de acessibilidade (tema claro/escuro, tamanho da fonte, alto contraste) e o link "Pular para o conteúdo principal".



## 2. Como rodar no seu computador

No terminal do VS Code (PowerShell, Windows), dentro da pasta `Lumina`:

```powershell
python -m venv venv
venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Abra no navegador: **http://127.0.0.1:5000**

**Conta de demonstração (dados fictícios):** usuário `demo`, senha `demo123`. Também existe o botão "Entrar no Modo Demonstração" na página de login.

## 3. Requisitos do professor e onde estão no site

| Requisito | Onde está |
|---|---|
| Cartões e cartões explicativos | `index.html` (recursos) e `painel.html` (métricas) |
| Abas de pesquisa | `lancamentos.html` (abas de tipo, busca e filtros) |
| Seção de contato com formulário | `index.html` (`#contato`) e validação em `main.js` |
| Carrossel de imagens (JS próprio, teclado, pausa, anterior, próximo) | `index.html` (`#telas`) e `main.js` |
| Imagens com alt descritivo | 4 SVG em `static/img/` |
| Modo claro/escuro (salvo, respeita `prefers-color-scheme`) | `main.js` e `style.css` |
| Rodapé | `base.html` |
| Página de login | `login.html` e `app.py` |
| Painel de acessibilidade | `base.html` e `main.js` |
| WCAG 2.1 e análise de contraste | `style.css`|

*Projeto acadêmico. Todos os dados exibidos no site são fictícios.*

## 4. Arquitetura e organização do projeto

O sistema foi desenvolvido utilizando Python com o microframework Flask, banco de dados relacional SQLite e front-end em HTML5, CSS3 e JavaScript puro (Vanilla JS):

Lumina/
├── app.py                     # Rotas Flask, controle de sessão e operações no banco SQLite
├── furo_delicado_demo.db      # Banco de dados SQLite com registros fictícios para demonstração
├── requirements.txt           # Dependências Python (Flask e Werkzeug)
├── .gitignore                 # Arquivos ignorados no versionamento Git
├── static/
│   ├── css/
│   │   └── style.css          # Variáveis de tema (claro/escuro/alto contraste) e layout responsivo
│   ├── js/
│   │   └── main.js            # Lógica do carrossel, acessibilidade, filtros e validação
│   └── img/                   # Ilustrações vetoriais (SVG) com atributos alt descritivos
└── templates/
    ├── base.html              # Template base (cabeçalho, painel de acessibilidade e rodapé)
    ├── index.html             # Landing page pública (apresentação, carrossel, cartões e contato)
    ├── login.html             # Tela de autenticação e acesso rápido ao Modo Demonstração
    ├── painel.html            # Resumo financeiro do dia/mês e ranking de serviços
    ├── lancamentos.html       # Histórico de movimentações com abas, busca e filtros
    └── novo.html              # Formulário dinâmico de registro de entradas e saídas