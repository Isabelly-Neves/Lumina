/* ==========================================================================
   FURO DELICADO — JAVASCRIPT PRINCIPAL
   Tema Claro/Escuro, Acessibilidade, Carrossel, Validação e Multi-serviços
   ========================================================================== */

document.addEventListener("DOMContentLoaded", () => {
  const htmlEl = document.documentElement;

  // 1. MODO CLARO / ESCURO (salva no localStorage e respeita prefers-color-scheme)
  const btnTema = document.getElementById("btn-tema");
  const temaSalvo = localStorage.getItem("fd-tema");
  const prefereEscuro = window.matchMedia("(prefers-color-scheme: dark)").matches;

  function aplicarTema(tema) {
    htmlEl.setAttribute("data-theme", tema);
    localStorage.setItem("fd-tema", tema);
    if (btnTema) {
      const isDark = tema === "dark";
      btnTema.setAttribute("aria-pressed", String(isDark));
      btnTema.textContent = isDark ? "Modo Claro" : "Modo Escuro";
    }
  }

  aplicarTema(temaSalvo || (prefereEscuro ? "dark" : "light"));

  if (btnTema) {
    btnTema.addEventListener("click", () => {
      const atual = htmlEl.getAttribute("data-theme");
      aplicarTema(atual === "dark" ? "light" : "dark");
    });
  }

  // 2. PAINEL DE ACESSIBILIDADE (Abrir/fechar, Fonte, Alto Contraste)
  const btnToggleA11y = document.getElementById("btn-toggle-a11y");
  const painelA11y = document.getElementById("painel-acessibilidade");
  if (btnToggleA11y && painelA11y) {
    btnToggleA11y.addEventListener("click", () => {
      const aberto = btnToggleA11y.getAttribute("aria-expanded") === "true";
      btnToggleA11y.setAttribute("aria-expanded", String(!aberto));
      painelA11y.hidden = aberto;
    });
  }

  let escalaFonte = parseFloat(localStorage.getItem("fd-font-scale") || "1");
  const statusFonte = document.getElementById("font-size-status");

  function aplicarFonte(escala) {
    escalaFonte = Math.min(1.25, Math.max(0.9, Number(escala.toFixed(2))));
    htmlEl.style.setProperty("--font-scale", escalaFonte);
    localStorage.setItem("fd-font-scale", String(escalaFonte));
    if (statusFonte) {
      statusFonte.textContent = `${Math.round(escalaFonte * 100)}%`;
    }
  }
  aplicarFonte(escalaFonte);

  document.getElementById("btn-font-inc")?.addEventListener("click", () => aplicarFonte(escalaFonte + 0.12));
  document.getElementById("btn-font-dec")?.addEventListener("click", () => aplicarFonte(escalaFonte - 0.12));

  const btnContraste = document.getElementById("btn-alto-contraste");
  function aplicarContraste(modo) {
    htmlEl.setAttribute("data-contrast", modo);
    localStorage.setItem("fd-contrast", modo);
    if (btnContraste) {
      btnContraste.setAttribute("aria-pressed", String(modo === "high"));
    }
  }
  aplicarContraste(localStorage.getItem("fd-contrast") || "normal");

  btnContraste?.addEventListener("click", () => {
    const atual = htmlEl.getAttribute("data-contrast");
    aplicarContraste(atual === "high" ? "normal" : "high");
  });

  document.getElementById("btn-reset-a11y")?.addEventListener("click", () => {
    aplicarTema("light");
    aplicarFonte(1);
    aplicarContraste("normal");
  });

  // 3. CARROSSEL ACESSÍVEL (Botões, Teclado, Pausa e prefers-reduced-motion)
  const slides = Array.from(document.querySelectorAll(".carousel-slide"));
  const dots = Array.from(document.querySelectorAll(".dot"));
  const statusCarrossel = document.getElementById("carousel-status");
  const btnPrev = document.getElementById("carousel-prev");
  const btnNext = document.getElementById("carousel-next");
  const btnPause = document.getElementById("carousel-pause");

  if (slides.length > 0) {
    let indiceAtual = 0;
    const reduzMovimento = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let pausado = reduzMovimento;
    let intervalo = null;

    function mostrarSlide(novoIndice) {
      indiceAtual = (novoIndice + slides.length) % slides.length;
      slides.forEach((slide, i) => {
        const ativo = i === indiceAtual;
        slide.classList.toggle("is-active", ativo);
        slide.setAttribute("aria-hidden", String(!ativo));
      });
      dots.forEach((dot, i) => {
        const ativo = i === indiceAtual;
        dot.classList.toggle("is-active", ativo);
        dot.setAttribute("aria-selected", String(ativo));
      });
      if (statusCarrossel) {
        statusCarrossel.textContent = `Exibindo slide ${indiceAtual + 1} de ${slides.length}`;
      }
    }

    function iniciarAuto() {
      if (intervalo) clearInterval(intervalo);
      if (!pausado) {
        intervalo = setInterval(() => mostrarSlide(indiceAtual + 1), 6000);
      }
    }

    btnPrev?.addEventListener("click", () => mostrarSlide(indiceAtual - 1));
    btnNext?.addEventListener("click", () => mostrarSlide(indiceAtual + 1));

    dots.forEach((dot) => {
      dot.addEventListener("click", () => {
        mostrarSlide(Number(dot.dataset.target));
      });
    });

    btnPause?.addEventListener("click", () => {
      pausado = !pausado;
      btnPause.setAttribute("aria-pressed", String(pausado));
      btnPause.textContent = pausado ? "Retomar apresentação" : "Pausar apresentação";
      if (pausado && intervalo) clearInterval(intervalo);
      else iniciarAuto();
    });

    document.querySelector(".carousel")?.addEventListener("keydown", (e) => {
      if (e.key === "ArrowLeft") mostrarSlide(indiceAtual - 1);
      if (e.key === "ArrowRight") mostrarSlide(indiceAtual + 1);
    });

    if (pausado && btnPause) {
      btnPause.setAttribute("aria-pressed", "true");
      btnPause.textContent = "Retomar apresentação";
    }
    iniciarAuto();
  }

  // 4. VALIDAÇÃO ACESSÍVEL DO FORMULÁRIO DE CONTATO
  const formContato = document.getElementById("form-contato");
  if (formContato) {
    formContato.addEventListener("submit", (e) => {
      e.preventDefault();
      let valido = true;

      const nome = document.getElementById("contato-nome");
      const email = document.getElementById("contato-email");
      const assunto = document.getElementById("contato-assunto");
      const mensagem = document.getElementById("contato-mensagem");
      const feedback = document.getElementById("contato-feedback");

      document.getElementById("erro-nome").textContent = "";
      document.getElementById("erro-email").textContent = "";
      document.getElementById("erro-assunto").textContent = "";
      document.getElementById("erro-mensagem").textContent = "";
      feedback.textContent = "";

      if (nome.value.trim().length < 3) {
        document.getElementById("erro-nome").textContent = "Informe seu nome completo (mínimo 3 letras).";
        valido = false;
      }
      if (!email.value.includes("@") || !email.value.includes(".")) {
        document.getElementById("erro-email").textContent = "Digite um endereço de e-mail válido.";
        valido = false;
      }
      if (!assunto.value) {
        document.getElementById("erro-assunto").textContent = "Selecione um assunto para o contato.";
        valido = false;
      }
      if (mensagem.value.trim().length < 10) {
        document.getElementById("erro-mensagem").textContent = "Escreva uma mensagem com pelo menos 10 caracteres.";
        valido = false;
      }

      if (valido) {
        feedback.textContent = "Mensagem enviada com sucesso! Retornaremos em breve.";
        formContato.reset();
      }
    });
  }

  // 5. ADICIONAR MÚLTIPLOS SERVIÇOS NA MESMA VISITA (/novo-lancamento)
  const btnAddItem = document.getElementById("btn-add-item");
  const listaItens = document.getElementById("lista-itens");
  if (btnAddItem && listaItens) {
    let contador = listaItens.querySelectorAll(".item-fieldset").length;
    btnAddItem.addEventListener("click", () => {
      contador += 1;
      const primeiro = listaItens.querySelector(".item-fieldset");
      const clone = primeiro.cloneNode(true);
      clone.querySelector("legend").textContent = `Item / Serviço ${contador}`;
      // limpa os campos copiados
      clone.querySelectorAll("input").forEach((inp) => { inp.value = ""; });
      clone.querySelectorAll("select").forEach((sel) => { sel.selectedIndex = 0; });
      // cada campo precisa de um id único (e o label precisa apontar para ele)
      clone.querySelectorAll("[id]").forEach((el) => {
        el.id = el.id.replace(/-\d+$/, "") + "-" + contador;
      });
      clone.querySelectorAll("label[for]").forEach((lab) => {
        lab.htmlFor = lab.htmlFor.replace(/-\d+$/, "") + "-" + contador;
      });
      listaItens.appendChild(clone);
      atualizarDetalhe(clone);
    });
  }

  // 6. LOCAL DA PERFURAÇÃO: o campo só aparece quando a categoria é "Perfuração"
  //    (sem JavaScript, o campo fica sempre visível e continua funcionando)
  function atualizarDetalhe(fieldset) {
    const selCategoria = fieldset.querySelector("[data-controla-detalhe]");
    const grupo = fieldset.querySelector("[data-grupo-detalhe]");
    if (!selCategoria || !grupo) return;
    const ehPerfuracao = selCategoria.value === "Perfuração";
    grupo.hidden = !ehPerfuracao;
    if (!ehPerfuracao) {
      const selLocal = grupo.querySelector("select");
      if (selLocal) selLocal.value = "";
    }
  }
  document.querySelectorAll(".item-fieldset").forEach(atualizarDetalhe);
  document.addEventListener("change", (e) => {
    if (e.target.matches("[data-controla-detalhe]")) {
      atualizarDetalhe(e.target.closest(".item-fieldset"));
    }
  });

  // 7. PARCELAS: o campo só aparece quando a forma de pagamento é "Cartão Crédito"
  const selPagamento = document.getElementById("lanc-pagamento");
  const grupoParcelas = document.getElementById("grupo-parcelas");
  function atualizarParcelas() {
    const credito = selPagamento.value === "Cartão Crédito";
    grupoParcelas.hidden = !credito;
    if (!credito) {
      const selParcelas = grupoParcelas.querySelector("select");
      if (selParcelas) selParcelas.value = "1";
    }
  }
  if (selPagamento && grupoParcelas) {
    atualizarParcelas();
    selPagamento.addEventListener("change", atualizarParcelas);
  }
});
