'use strict';

const VOLTA = 2 * Math.PI;
const ORBITA = {
  STAR_COUNT: 8,
  RADIUS_X: 0.82,       // Semieixos em frações da altura da arte.
  RADIUS_Y: 0.38,
  ORBIT_SPEED: VOLTA / 30, // Radianos por segundo, comuns ao anel e à elipse.
  TILT_ANGLE: 66 * Math.PI / 180,
  ROTATION_ANGLE: -15 * Math.PI / 180,
  SCALE_MIN: 0.55,
  SCALE_MAX: 1.34,
};

function configurarAcesso() {
  const acesso = document.querySelector('.acesso');
  const formulario = document.querySelector('#login');
  const email = document.querySelector('#email');
  const senha = document.querySelector('#senha');
  const revelar = document.querySelector('#revelar');
  const aviso = document.querySelector('#aviso');
  const entrar = document.querySelector('#entrar');

  revelar.hidden = false;
  revelar.addEventListener('click', () => {
    const exibir = senha.type === 'password';
    senha.type = exibir ? 'text' : 'password';
    revelar.setAttribute('aria-pressed', String(exibir));
  });

  const abrirMesa = configurarTransicao();

  entrar.disabled = false;
  formulario.addEventListener('submit', async (evento) => {
    evento.preventDefault();
    if (entrar.disabled) return;
    entrar.disabled = true;
    aviso.textContent = '';
    try {
      const resposta = await fetch('/app/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: email.value.trim(), password: senha.value }),
      });
      if (resposta.status === 401) {
        aviso.textContent = texto('login.invalido');
        return;
      }
      const dados = resposta.ok ? await resposta.json() : null;
      if (dados?.status !== 'success') {
        aviso.textContent = texto('login.erro');
        return;
      }
      formulario.reset();
      await abrirMesa(dados.nome_personagem);
    } catch {
      aviso.textContent = texto('login.erro');
    } finally {
      entrar.disabled = false;
    }
  });
}

// As coordenadas seguem os 735 × 1094 da arte. Os pontos ficam nas paisagens.
function criarParticulas(camada) {
  const pontos = [
    [316, 316], [355, 300], [391, 329], [420, 271], [483, 297],
    [144, 690], [166, 636], [185, 612], [210, 671], [265, 689], [284, 627],
    [337, 685], [377, 652], [401, 702], [454, 677], [508, 735], [576, 761],
    [315, 979], [351, 936], [389, 970], [419, 928], [468, 954], [492, 979],
  ];
  return pontos.map(([x, y], indice) => {
    const ponto = document.createElement('span');
    const raio = 2 + (indice % 4) * 0.5;
    ponto.className = 'faisca';
    ponto.style.left = `${x - raio}px`;
    ponto.style.top = `${y - raio}px`;
    ponto.style.width = `${2 * raio}px`;
    ponto.style.backgroundColor = y > 600 && y < 800 && x > 300 ? '#c6efff' : '#ffdf8b';
    camada.append(ponto);
    return ponto;
  });
}

function criarEstrelas(arte) {
  const modelo = document.querySelector('#modelo-estrela').content.firstElementChild;
  const tamanhos = [1, 0.65, 0.8, 0.55];
  const anguloAureo = Math.PI * (3 - Math.sqrt(5));
  return Array.from({length: ORBITA.STAR_COUNT}, (_, i) => {
    const elemento = modelo.cloneNode(true);
    const tamanho = tamanhos[i % tamanhos.length];
    arte.append(elemento);
    return {
      elemento,
      angulo: VOLTA * (i + 0.5) / ORBITA.STAR_COUNT,
      tamanho,
      blinkSpeed: 0.9 + (i * 0.37) % 1.3,
      phaseOffset: i * anguloAureo,
    };
  });
}

function criarOrbita(arte) {
  const anel = arte.querySelector('.anel-celeste');
  const estrelas = criarEstrelas(arte);
  const cosRotacao = Math.cos(ORBITA.ROTATION_ANGLE);
  const sinRotacao = Math.sin(ORBITA.ROTATION_ANGLE);
  let raioX, raioY, alcanceZ;
  let tempo = 0;
  let anterior = null;
  let quadro = null;

  function desenhar() {
    const giro = tempo * ORBITA.ORBIT_SPEED;
    anel.style.transform = `rotate(${-giro}rad)`;
    for (const estrela of estrelas) {
      const theta = estrela.angulo - giro;
      const seno = Math.sin(theta);
      // Inclina a elipse em X e gira o resultado no plano da tela.
      const u = raioX * Math.cos(theta);
      const v = raioY * seno;
      const z = alcanceZ * seno;
      const x = u * cosRotacao - v * sinRotacao;
      const y = u * sinRotacao + v * cosRotacao;
      const profundidade = alcanceZ ? (1 + z / Math.abs(alcanceZ)) / 2 : 0.5;
      const escala = ORBITA.SCALE_MIN + profundidade * (ORBITA.SCALE_MAX - ORBITA.SCALE_MIN);
      const pulso = Math.sin(tempo * estrela.blinkSpeed + estrela.phaseOffset);
      const estilo = estrela.elemento.style;
      // Só troca a camada ao atravessar o plano da imagem.
      const frente = z > 0;
      if (frente !== estrela.frente) {
        estrela.frente = frente;
        estilo.zIndex = frente ? '13' : '5';
      }
      estilo.transform = `translate3d(${x}px, ${y}px, ${z}px) translate(-50%, -50%) scale(${escala * estrela.tamanho})`;
      estilo.opacity = 0.4 + 0.3 * profundidade + 0.07 * pulso;
    }
  }

  function dimensionar() {
    const altura = arte.getBoundingClientRect().height;
    // Reserva espaço entre as pontas das estrelas e a moldura.
    const limite = document.documentElement.clientWidth / 2 - 26;
    raioX = Math.min(altura * ORBITA.RADIUS_X, limite);
    raioY = altura * ORBITA.RADIUS_Y * Math.cos(ORBITA.TILT_ANGLE);
    alcanceZ = altura * ORBITA.RADIUS_Y * Math.sin(ORBITA.TILT_ANGLE);
    arte.style.setProperty('--escala-arte', altura / 1094);
    arte.style.setProperty('--eixo-x', `${2 * raioX}px`);
    arte.style.setProperty('--eixo-y', `${2 * raioY}px`);
    desenhar();
  }

  function avancar(agora) {
    const deltaTime = anterior === null ? 0 : (agora - anterior) / 1000;
    anterior = agora;
    tempo += deltaTime;
    desenhar();
    quadro = requestAnimationFrame(avancar);
  }

  arte.style.setProperty('--rotacao', `${ORBITA.ROTATION_ANGLE}rad`);
  dimensionar();
  const observador = new ResizeObserver(dimensionar);
  observador.observe(arte);
  observador.observe(arte.parentElement);

  return function pausar(pausado) {
    if (pausado) {
      if (quadro !== null) cancelAnimationFrame(quadro);
      quadro = null;
      anterior = null;
    } else if (quadro === null) {
      quadro = requestAnimationFrame(avancar);
    }
  };
}

function configurarLuzes() {
  const camada = document.querySelector('.luz');
  if (!camada.animate) return;

  const pausarOrbita = criarOrbita(document.querySelector('.arte'));
  const brilhos = camada.querySelectorAll('#brilhos circle');
  const particulas = criarParticulas(camada);
  const cicloMs = 10_000;
  const animacoes = [];

  function animar(elemento, quadros, fase = 0, easing = 'linear') {
    const efeito = elemento.animate(quadros, {
      duration: cicloMs, iterations: Infinity, delay: -fase * cicloMs, easing,
    });
    animacoes.push(efeito);
  }

  function iniciar() {
    animar(camada.querySelector('#selo'), [
      { transform: 'rotate(0deg)', opacity: 0.42 },
      { transform: 'rotate(180deg)', opacity: 0.95 },
      { transform: 'rotate(360deg)', opacity: 0.42 },
    ]);
    brilhos.forEach((brilho, i) => {
      animar(brilho, { opacity: [0.14, 0.65, 0.14] }, i / brilhos.length, 'ease-in-out');
    });
    particulas.forEach((ponto, i) => {
      const vento = i % 2 ? -7 : 7;
      const altura = 26 + (i % 5) * 6;
      // A partícula some antes de reiniciar. Fases distintas evitam um pulso em bloco.
      animar(ponto, [
        { transform: 'translate(0, 0)', opacity: 0 },
        { transform: `translate(${vento}px, ${-altura / 2}px)`, opacity: 1 },
        { transform: `translate(0, ${-altura}px)`, opacity: 0 },
      ], ((i * 7) % particulas.length) / particulas.length);
    });
  }

  const reduzirMovimento = matchMedia('(prefers-reduced-motion: reduce)');
  function atualizarVisibilidade() {
    const pausado = reduzirMovimento.matches || document.hidden || camada.closest('main').hidden;
    pausarOrbita(pausado);
    for (const efeito of animacoes) {
      if (pausado) efeito.pause();
      else efeito.play();
    }
  }

  camada.hidden = false;
  iniciar();
  reduzirMovimento.addEventListener('change', atualizarVisibilidade);
  document.addEventListener('visibilitychange', atualizarVisibilidade);
  window.addEventListener('mushoko:hub', atualizarVisibilidade);
  atualizarVisibilidade();
}

catalogoPronto.then(configurarAcesso);
configurarLuzes();
