'use strict';

const cadastro = document.querySelector('#cadastro');
const recuperacao = document.querySelector('#recuperacao');
const iniciar = document.querySelector('#form-recuperacao');
const codigo = document.querySelector('#form-codigo');
const novaSenha = document.querySelector('#form-nova-senha');
const loginAviso = document.querySelector('#aviso');
let resetToken = '';
let emailRecuperacao = '';

function mostrarEtapa(etapa) {
  for (const form of [iniciar, codigo, novaSenha]) {
    form.hidden = form !== etapa;
  }
  if (recuperacao.open) etapa.querySelector('input').focus();
}

const criarConta = document.querySelector('#criar');
catalogoPronto.then(() => { criarConta.disabled = false; });
criarConta.addEventListener('click', () => cadastro.showModal());
document.querySelector('#esqueceu-senha').addEventListener('click', () => {
  mostrarEtapa(iniciar);
  recuperacao.showModal();
});

for (const dialogo of [cadastro, recuperacao]) {
  dialogo.querySelector('.fechar-contas').addEventListener('click', () => dialogo.close());
  dialogo.addEventListener('close', () => {
    dialogo.querySelectorAll('form').forEach(form => form.reset());
    dialogo.querySelector('[role="status"]').textContent = '';
    if (dialogo === recuperacao) {
      resetToken = '';
      emailRecuperacao = '';
    }
  });
}

async function enviar(signal, rota, dados, erroPadrao) {
  const resposta = await fetch(`/app/${rota}`, {
    method: 'POST', signal,
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(dados),
  });
  if (!resposta.ok) {
    throw new Error(rota === 'register' && resposta.status === 400 ? texto('cadastro.duplicado') : erroPadrao);
  }
  return resposta.status === 204 ? null : resposta.json();
}

function receber(form, acao) {
  const aviso = form.closest('dialog').querySelector('[role="status"]');
  const botao = form.querySelector('[type="submit"]');
  form.addEventListener('submit', async (evento) => {
    evento.preventDefault();
    if (botao.disabled) return;
    const dialogo = form.closest('dialog');
    const pedido = new AbortController();
    const cancelar = () => pedido.abort();
    dialogo.addEventListener('close', cancelar);
    botao.disabled = true;
    aviso.textContent = '';
    try {
      await acao(Object.fromEntries(new FormData(form)), pedido.signal, aviso);
    } catch (erro) {
      if (!dialogo.open || pedido.signal.aborted) return;
      aviso.textContent = erro instanceof TypeError ? texto('erro.conexao') : erro.message;
    } finally {
      dialogo.removeEventListener('close', cancelar);
      botao.disabled = false;
    }
  });
}

function validarConfirmacao(dados) {
  if (dados.senha !== dados.confirmacao) throw new Error(texto('erro.senhas'));
}

receber(document.querySelector('#form-cadastro'), async (dados, signal) => {
  validarConfirmacao(dados);
  await enviar(signal, 'register', {
    email: dados.email.trim(), password: dados.senha, nome_personagem: dados.personagem.trim(),
  }, texto('cadastro.erro'));
  cadastro.close();
  loginAviso.textContent = texto('cadastro.sucesso');
});

receber(iniciar, async (dados, signal, aviso) => {
  await enviar(signal, 'password-reset/request', {
    email: dados.email.trim(), nome_personagem: dados.personagem.trim(),
  }, texto('recuperacao.erro'));
  emailRecuperacao = dados.email.trim();
  mostrarEtapa(codigo);
  aviso.textContent = texto('recuperacao.enviado');
});

receber(codigo, async (dados, signal) => {
  const resposta = await enviar(signal, 'password-reset/verify', {
    email: emailRecuperacao, codigo: dados.codigo.trim(),
  }, texto('recuperacao.invalido'));
  if (typeof resposta?.reset_token !== "string" || !resposta.reset_token.trim()) {
    throw new Error(texto('recuperacao.falha'));
  }
  codigo.reset();
  resetToken = resposta.reset_token;
  mostrarEtapa(novaSenha);
});

receber(novaSenha, async (dados, signal) => {
  validarConfirmacao(dados);
  await enviar(signal, 'password-reset/confirm', {
    reset_token: resetToken, nova_senha: dados.senha,
  }, texto('recuperacao.expirada'));
  recuperacao.close();
  loginAviso.textContent = texto('recuperacao.sucesso');
});
