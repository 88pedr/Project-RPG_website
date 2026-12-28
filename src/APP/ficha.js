'use strict';

const tiposRank = ['sem_rank', 'iniciante', 'intermediario', 'avancado', 'santo', 'rei', 'imperador', 'deus'];

function criarCampo(nome, tipo, valor) {
  const campo = document.createElement('label');
  const rotulo = document.createElement('span');
  rotulo.textContent = texto('ficha.' + nome);
  campo.append(rotulo);
  if (tipo === 'par') {
    const numeros = document.createElement('span');
    numeros.className = 'ficha-par';
    for (const coluna of ['atual', 'maximo']) {
      const controle = document.createElement('input');
      controle.type = 'number';
      controle.name = nome + '_' + coluna;
      controle.min = '0';
      controle.max = '1000000';
      controle.required = true;
      controle.value = valor[coluna];
      controle.setAttribute('aria-label', rotulo.textContent + ' ' + texto('ficha.' + coluna));
      if (coluna === 'maximo') numeros.append('/');
      numeros.append(controle);
    }
    // Os dois controles têm nomes acessíveis independentes.
    const grupo = document.createElement('div');
    grupo.append(rotulo, numeros);
    return grupo;
  }

  if (tipo === 'longo') campo.className = 'ficha-campo-longo';
  const controle = document.createElement(tipo === 'rank' ? 'select' : tipo === 'longo' ? 'textarea' : 'input');
  controle.name = nome;
  if (tipo === 'rank') {
    for (const rank of tiposRank) {
      controle.add(new Option(texto('rank.' + rank), rank));
    }
  } else {
    controle.maxLength = nome === 'nome' ? 80 : tipo === 'longo' ? 2000 : 200;
    controle.required = nome === 'nome';
  }
  controle.value = valor;
  campo.append(controle);
  return campo;
}

async function iniciarFicha() {
  const formulario = document.querySelector('#form-ficha');
  const foto = document.querySelector('#form-foto');
  const aviso = document.querySelector('#aviso-ficha');
  const resposta = await fetch('/app/ficha', {cache: 'no-store'});
  if (resposta.status === 401) return location.replace('/');
  if (!resposta.ok) throw new Error('ficha');
  const ficha = await resposta.json();
  const definicao = await fetch('ficha-campos.json');
  if (!definicao.ok) throw new Error('campos');
  const grupos = await definicao.json();
  const destino = document.querySelector('#ficha-grupos');

  for (const [nomeGrupo, campos] of Object.entries(grupos)) {
    const bloco = document.createElement('fieldset');
    const legenda = document.createElement('legend');
    legenda.textContent = texto('grupo.' + nomeGrupo);
    bloco.append(legenda);
    if (nomeGrupo === 'identidade') bloco.append(criarCampo('nome', 'texto', ficha.nome_personagem));
    for (const [nome, tipo] of Object.entries(campos)) bloco.append(criarCampo(nome, tipo, ficha.campos[nome]));
    destino.append(bloco);
  }
  formulario.hidden = false;

  formulario.addEventListener('submit', async evento => {
    evento.preventDefault();
    const botao = formulario.querySelector('button');
    botao.disabled = true;
    aviso.textContent = '';
    const valores = new FormData(formulario);
    const campos = {};
    for (const [nome, tipo] of Object.entries(Object.assign({}, ...Object.values(grupos)))) {
      campos[nome] = tipo === 'par'
        ? { atual: Number(valores.get(nome + '_atual')), maximo: Number(valores.get(nome + '_maximo')) }
        : valores.get(nome);
    }
    if (['pv', 'pm'].some(chave => campos[chave].atual > campos[chave].maximo)) {
      aviso.textContent = texto('ficha.recurso_invalido');
      botao.disabled = false;
      return;
    }
    try {
      const salvo = await fetch('/app/ficha', {
        method: 'PUT',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ nome_personagem: valores.get('nome'), campos }),
      });
      if (salvo.status === 401) return location.replace('/');
      if (!salvo.ok) throw new Error('ficha');
      formulario.elements.nome.value = (await salvo.json()).nome_personagem;
      aviso.textContent = texto('ficha.salva');
    } catch {
      aviso.textContent = texto('ficha.erro');
    } finally {
      botao.disabled = false;
    }
  });

  const imagem = document.querySelector('#foto-personagem');
  if (ficha.tem_foto) mostrarFoto(imagem);
  const arquivo = document.querySelector('#arquivo-foto');
  const botao = foto.querySelector('button');
  const avisoFoto = document.querySelector('#aviso-foto');
  botao.disabled = false;
  foto.addEventListener('submit', async evento => {
    evento.preventDefault();
    botao.disabled = true;
    avisoFoto.textContent = '';
    try {
      if (await enviarFoto(arquivo.files[0])) {
        mostrarFoto(imagem);
        foto.reset();
        avisoFoto.textContent = texto('foto.salva');
      }
    } catch (erro) {
      avisoFoto.textContent = texto(erro.message === 'foto.tamanho' ? 'foto.tamanho' : 'foto.invalida');
    } finally {
      botao.disabled = false;
    }
  });
}

catalogoPronto.then(iniciarFicha).catch(() => {
  document.querySelector('#aviso-ficha-pagina').textContent = texto('ficha.erro');
});
