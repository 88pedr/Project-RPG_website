'use strict';

function mostrarFoto(imagem) {
  imagem.hidden = true;
  imagem.addEventListener('load', () => { imagem.hidden = false; }, { once: true });
  imagem.src = '/app/foto?v=' + Date.now();
}

async function enviarFoto(arquivo) {
  const resposta = await fetch('/app/foto', {
    method: 'PUT', headers: { 'Content-Type': arquivo.type }, body: arquivo,
  });
  if (resposta.status === 401) { location.replace('/'); return false; }
  if (resposta.status === 413) throw new Error('foto.tamanho');
  if (!resposta.ok) throw new Error('foto.invalida');
  return true;
}
