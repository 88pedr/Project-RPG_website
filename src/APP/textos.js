'use strict';

const chaveCache = 'mushoko.textos.pt-BR.v1';
let mensagens = {};

function texto(chave) {
  return mensagens[chave] || chave;
}

function aplicarTextos(raiz) {
  for (const elemento of raiz.querySelectorAll('[data-texto]')) {
    elemento.textContent = texto(elemento.dataset.texto);
  }
  for (const atributo of ['aria-label', 'placeholder', 'alt']) {
    const origem = 'data-' + atributo;
    for (const elemento of raiz.querySelectorAll('[' + origem + ']')) {
      elemento.setAttribute(atributo, texto(elemento.getAttribute(origem)));
    }
  }
}

function validarCatalogo(dados) {
  if (dados?.idioma !== 'pt-BR' || !dados.textos) return {};
  return Object.fromEntries(Object.entries(dados.textos).filter(([chave, valor]) =>
    /^[a-z]+\.[a-z_]+$/.test(chave) && typeof valor === 'string' && valor.trim()
  ));
}

async function buscarCatalogo(url) {
  try {
    const resposta = await fetch(url, {cache: 'no-store', signal: AbortSignal.timeout(3000)});
    if (resposta.ok) return validarCatalogo(await resposta.json());
  } catch { /* Rede indisponível ou resposta inválida. */ }
  return {};
}

async function iniciarTextos() {
  let salvo = {};
  try {
    salvo = validarCatalogo(JSON.parse(localStorage.getItem(chaveCache)));
  } catch { /* Cache bloqueado ou corrompido. */ }
  const [base, remoto] = await Promise.all([
    buscarCatalogo('pt-BR.json'), buscarCatalogo('/app/textos')
  ]);
  mensagens = {...base, ...salvo, ...remoto};
  if (Object.keys(remoto).length) {
    try {
      localStorage.setItem(chaveCache, JSON.stringify({idioma: 'pt-BR', textos: mensagens}));
    } catch { /* A página funciona também sem armazenamento persistente. */ }
  }
  aplicarTextos(document);
}

const catalogoPronto = iniciarTextos();

document.addEventListener('invalid', ({target}) => {
  if (!(target instanceof HTMLInputElement)) return;
  const v = target.validity;
  const chave = v.typeMismatch ? 'erro.email' : v.patternMismatch ? 'erro.nome'
    : v.tooShort ? 'erro.curta' : 'erro.obrigatorio';
  target.setCustomValidity(texto(chave));
}, true);
document.addEventListener('input', ({target}) => {
  if (target instanceof HTMLInputElement) target.setCustomValidity('');
});
document.addEventListener('reset', ({target}) => {
  target.querySelectorAll('input').forEach(campo => campo.setCustomValidity(''));
});
