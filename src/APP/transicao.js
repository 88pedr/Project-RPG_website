'use strict';

function configurarTransicao() {
  const dialogo = document.querySelector('#transicao');
  const video = document.querySelector('#cena-eris');
  const rasgo = document.querySelector('#rasgo-transicao');
  const trilha = document.querySelector('#trilha-ambiente');
  const corte = document.querySelector('#som-corte');
  const botaoAudio = document.querySelector('#audio-login');
  const volume = 0.19;
  const reduzido = matchMedia('(prefers-reduced-motion: reduce)');
  let somPermitido = true;
  try { somPermitido = localStorage.getItem('mushoko.audio') !== 'mudo'; }
  catch { /* A preferência permanece na sessão da página. */ }

  const esperar = (ms) => new Promise(resolve => setTimeout(resolve, ms));

  function refletirAudio() {
    const ativo = !trilha.paused;
    botaoAudio.textContent = texto(ativo ? 'audio.silenciar' : 'audio.ativar');
    botaoAudio.setAttribute('aria-pressed', String(ativo));
    window.dispatchEvent(new CustomEvent('mushoko:audio', { detail: ativo }));
    return ativo;
  }

  async function tocarTrilha() {
    if (somPermitido) {
      trilha.volume = volume;
      try { await trilha.play(); }
      catch { /* O controle oferece uma nova tentativa por gesto do usuário. */ }
    }
    return refletirAudio();
  }

  async function alternarAudio() {
    somPermitido = trilha.paused;
    try { localStorage.setItem('mushoko.audio', somPermitido ? 'ativo' : 'mudo'); }
    catch { /* A preferência permanece na sessão da página. */ }
    if (somPermitido) {
      corte.pause();
      return tocarTrilha();
    }
    trilha.pause();
    return refletirAudio();
  }

  async function encerrarTrilha() {
    if (!trilha.paused && !reduzido.matches) {
      for (let passo = 5; passo > 0; passo--) {
        trilha.volume = volume * passo / 5;
        await esperar(60);
      }
    }
    trilha.pause();
    refletirAudio();
  }

  async function tocarVideo() {
    let encerrar;
    const fim = new Promise(resolve => { encerrar = resolve; });
    const limite = setTimeout(encerrar, 11_500);
    video.addEventListener('ended', encerrar, { once: true });
    video.addEventListener('error', encerrar, { once: true });
    video.muted = !somPermitido;
    video.src = video.dataset.src;
    video.play().catch(erro => {
      if (erro.name !== 'NotAllowedError' || video.muted) return encerrar();
      video.muted = true;
      video.play().catch(encerrar);
    });
    await fim;
    clearTimeout(limite);
    video.removeEventListener('ended', encerrar);
    video.removeEventListener('error', encerrar);
    video.pause();
    video.removeAttribute('src');
    video.load();
  }

  dialogo.addEventListener('cancel', evento => evento.preventDefault());
  botaoAudio.addEventListener('click', alternarAudio);
  tocarTrilha();

  function mostrarMesa(ficha) {
    window.mostrarPainelJogador({
      nomePersonagem: ficha.nome_personagem,
      nivel: ficha.nivel,
      temFoto: ficha.tem_foto,
      aoSair: async () => {
        const resposta = await fetch('/app/logout', { method: 'POST' });
        if (!resposta.ok) throw new Error('logout');
        location.assign('/');
      },
      alternarAudio,
      audioAtivo: !trilha.paused,
    });
    window.dispatchEvent(new Event('mushoko:hub'));
  }

  async function carregarFicha() {
    const resposta = await fetch('/app/ficha', { cache: 'no-store', signal: AbortSignal.timeout(3500) });
    if (!resposta.ok) throw new Error('ficha');
    return resposta.json();
  }

  if (new URLSearchParams(location.search).has('mesa')) {
    carregarFicha().then(mostrarMesa, () => history.replaceState(null, '', '/src/APP/'));
  }

  return async function abrirMesa(nomePersonagem) {
    dialogo.showModal();
    const preparar = Promise.resolve().then(() => window.prepararPainelJogador()).catch(() => {});
    const ficha = carregarFicha().catch(() => ({ nome_personagem: nomePersonagem }));
    const pronto = Promise.race([preparar, esperar(2500)]);
    await encerrarTrilha();
    const [, , dados] = await Promise.all([pronto, reduzido.matches ? esperar(500) : tocarVideo(), ficha]);
    const animar = !reduzido.matches;
    if (animar) rasgo.hidden = false;
    dialogo.close();
    mostrarMesa(dados);

    if (animar) {
      corte.volume = 0.28;
      if (somPermitido) corte.play().catch(() => {});
      await esperar(800);
      corte.pause();
      rasgo.hidden = true;
    }
    tocarTrilha();
  };
}
