(() => {
  if (!new URLSearchParams(location.search).has('mesa')) {
    document.documentElement.classList.add('entrada-pronta');
  }
  const panorama = 'midia/panorama-hub.webp';
  const modulos = [
    ['combate', 'M4 3l6 2 15 17-3 3L5 9z M19 26l7-7 M23 23l6 6 M19 9l3-4 6-2-1 6-7 7 M12 19l-5 4 3 3 5-5 M6 19l7 7 M9 23l-6 6'],
    ['ficha', 'M6 3h20v26H6z M12 11a4 4 0 1 0 8 0 4 4 0 1 0-8 0 M10 21a6 5 0 0 1 12 0 M11 25h10'],
    ['itens', 'M3 14V9q0-4 4-4h18q4 0 4 4v5H3v13h26V14 M8 5v22 M24 5v22 M14 14v5h4v-5'],
    ['mapa', 'M3 8l9-4 8 4 9-4v20l-9 4-8-4-9 4z M12 4v20 M20 8v20']
  ];
  const icone = (traco, classe) =>
    `<svg class="${classe}" viewBox="0 0 32 32" aria-hidden="true"><path d="${traco}"/></svg>`;

  window.prepararPainelJogador = () => {
    const imagem = new Image();
    imagem.src = panorama;
    return imagem.decode().catch(() => {});
  };

  function montarCartoes() {
    return modulos.map(([modulo, traco]) => `
      <li>
        <button type="button" class="hub-card hub-card-${modulo}" data-modulo="${modulo}" aria-labelledby="hub-${modulo}">
          <span class="hub-card-titulo">${icone(traco, 'hub-icone')}<span id="hub-${modulo}" data-texto="painel.${modulo}"></span></span>
          <span class="hub-card-descricao" data-texto="painel.${modulo}_descricao"></span>
          ${icone(traco, 'hub-marca')}
        </button>
      </li>`).join('');
  }

  function montarPainel() {
    const painel = document.createElement('main');
    painel.id = 'painel-jogador';
    painel.innerHTML = `
      <div class="hub-fundo" aria-hidden="true"></div>
      <header class="hub-hud">
        <div class="hub-jogador">
          <span class="hub-avatar" aria-hidden="true"><img alt="" hidden></span>
          <div class="hub-identidade">
            <h1 tabindex="-1"></h1>
            <span class="hub-nivel"><span data-texto="painel.nivel_rotulo"></span> <span class="hub-valor-nivel"></span></span>
          </div>
        </div>
        <div class="hub-acoes">
          <button type="button" id="hub-audio" class="hub-controle" aria-pressed="false">
            ${icone('M4 12h6l8-7v22l-8-7H4z M23 11a8 8 0 0 1 0 10 M26 7a13 13 0 0 1 0 18', 'hub-icone')}
            <span data-texto="painel.audio"></span>
          </button>
          <button type="button" id="hub-sair" class="hub-controle">
            ${icone('M15 5H6v22h9 M19 8l8 8-8 8 M12 16h15', 'hub-icone')}
            <span data-texto="painel.sair"></span>
          </button>
        </div>
      </header>
      <section class="hub-mesa" aria-labelledby="hub-titulo">
        <h2 id="hub-titulo" data-texto="painel.mesa"></h2>
        <div class="hub-divisor" aria-hidden="true"><svg viewBox="-16 -16 32 32"><use href="#estrela"/></svg></div>
        <ul class="hub-cartoes">${montarCartoes()}</ul>
      </section>
      <dialog class="hub-dialogo" aria-labelledby="hub-dialogo-titulo">
        <h2 id="hub-dialogo-titulo"></h2>
        <p class="hub-dialogo-descricao"></p>
        <form method="dialog"><button class="hub-controle" autofocus data-texto="painel.fechar"></button></form>
      </dialog>`;
    aplicarTextos(painel);
    return painel;
  }

  window.mostrarPainelJogador = ({ nomePersonagem, nivel = 0, temFoto = false, aoSair, alternarAudio, audioAtivo } = {}) => {
    const painel = montarPainel();
    const titulo = painel.querySelector('h1');
    const nome = typeof nomePersonagem === 'string' ? nomePersonagem.trim() : '';
    titulo.textContent = nome || texto('painel.personagem_sem_nome');
    painel.querySelector('.hub-valor-nivel').textContent = String(nivel);
    if (temFoto) mostrarFoto(painel.querySelector('.hub-avatar img'));
    const dialogo = painel.querySelector('.hub-dialogo');
    for (const botao of painel.querySelectorAll('[data-modulo]')) {
      botao.addEventListener('click', () => {
        if (botao.dataset.modulo === 'mapa') {
          location.assign('/app/atlas/');
          return;
        }
        if (botao.dataset.modulo === 'ficha') {
          const ficha = new URL('/app/grimorio/pages/index.html', location.origin);
          const campanha = new URLSearchParams(location.search).get('campaign_id');
          if (campanha) ficha.searchParams.set('campaign_id', campanha);
          location.assign(ficha);
          return;
        }
        const chave = 'painel.' + botao.dataset.modulo;
        dialogo.querySelector('h2').textContent = texto(chave);
        dialogo.querySelector('.hub-dialogo-descricao').textContent = texto(chave + '_descricao');
        dialogo.showModal();
      });
    }

    const audio = painel.querySelector('#hub-audio');
    const atualizarAudio = ativo => audio.setAttribute('aria-pressed', String(Boolean(ativo)));
    const receberAudio = evento => atualizarAudio(evento.detail);
    atualizarAudio(audioAtivo);
    window.addEventListener('mushoko:audio', receberAudio);
    audio.addEventListener('click', async () => atualizarAudio(await alternarAudio?.()));
    painel.querySelector('#hub-sair').addEventListener('click', async (evento) => {
      const botao = evento.currentTarget;
      botao.disabled = true;
      try {
        await aoSair?.();
      } catch {
        botao.disabled = false;
        return;
      }
      window.removeEventListener('mushoko:audio', receberAudio);
      painel.remove();
      document.body.classList.remove('hub-ativo');
    });

    document.querySelectorAll('body > main').forEach(main => { main.hidden = true; });
    document.body.classList.add('hub-ativo');
    document.body.append(painel);
    // O histórico deve restaurar a mesa mesmo quando o navegador descarta a página.
    history.replaceState(null, '', '/src/APP/?mesa=1');
    window.scrollTo(0, 0);
    titulo.focus({ preventScroll: true });
  };
})();
