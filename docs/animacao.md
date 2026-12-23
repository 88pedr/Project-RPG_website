# Mushoku Tensei · Acesso · Estilo A

Abra [src/APP/index.html](../src/APP/index.html) em um navegador atualizado.
Mantenha `front.js` e `style.css` ao lado do HTML e a ilustração original
em `images/mushoku-tensei.jpeg`. A página funciona offline.

Com JavaScript habilitado, a animação começa automaticamente ao abrir
ou recarregar a página, inclusive com movimento reduzido no sistema.
A cena não tem controle de pausa. As configurações do navegador e do
sistema permanecem intactas.

## Escopo

Esta é a interface visual. Use apenas dados de teste. Entrar e Criar conta
exibem um aviso local de indisponibilidade. Não há envio, validação de
credenciais, cadastro, persistência ou sessão implementados nesta tela.
O exemplo de integração entre Python e Rust é independente da tela de acesso.

## Como funciona

- HTML mantém a ordem da leitura e os controles acessíveis por teclado.
  O arquivo [style.css](../src/APP/style.css) reúne os estilos da tela.
  Os degradês e as máscaras misturam o papel com as margens da ilustração.
  O tamanho reservado aos controles mantém os campos abaixo da arte.
  Em janelas muito baixas a página rola verticalmente para preservar a leitura.
- SVG desenha a moldura, as constelações, os ícones e os efeitos de luz.
  A camada de luz usa as mesmas coordenadas de 735 × 1094 do JPEG. Assim, um
  ponto do desenho continua alinhado ao mesmo castelo quando a janela muda.
  Um canvas exigiria dimensionar a superfície e redesenhá-la a cada quadro.
  Não há modelos 3D que justifiquem Three.js ou WebGL.
- JavaScript nativo usa eventos do DOM para alternar a visibilidade da senha,
  informar a indisponibilidade das ações e acompanhar a aba. A página tem
  poucos estados locais. React ou Vue trariam dependências e outra camada
  de manutenção para esses controles. O JS não lê os valores digitados.
- Dentro da arte, a Web Animations API cria a rotação do selo, seis brilhos
  e 23 partículas. O ciclo dura 10 segundos. Atrasos negativos distribuem as
  partículas ao longo do ciclo e cada uma some antes de voltar ao início.
  O selo e as faíscas usam caixas próprias para evitar recálculos de layout
  do SVG a cada quadro. A API permite suspender e retomar o conjunto
  sem repetir regras para cada partícula. GSAP e Anime.js
  seriam úteis para sequências complexas. Aqui o navegador controla o ciclo.
- visibilitychange suspende a órbita e os efeitos enquanto a aba estiver
  oculta e retoma tudo automaticamente quando ela volta a ficar visível.
  O JPEG não oferece camadas separadas de cabelo ou dragão.
  Animar esses elementos individualmente requer quadros ou camadas próprias.

## Círculo do pergaminho e órbita das estrelas

O SVG .anel-celeste reúne os círculos finos, o pontilhado e seis estrelas
com aro. Ele gira como uma peça atrás da ilustração. A máscara externa
suaviza os extremos sem girar a moldura ou as constelações laterais.
A elipse inclinada usa o mesmo desenho de estrela e a mesma tinta das
constelações, com traços finos e sem o halo amarelo.

O objeto `ORBITA` no início de [front.js](../src/APP/front.js) controla o efeito.

- STAR_COUNT distribui 8 estrelas na elipse a intervalos de 2π/8, ou 45 graus.
- RADIUS_X e RADIUS_Y são os semieixos da elipse, em frações da altura da
  ilustração. ResizeObserver ajusta a largura ao espaço disponível e mantém
  os dois arcos SVG alinhados ao percurso.
- ORBIT_SPEED usa radianos por segundo. O valor 2π/30 produz uma volta
  em 30 segundos. O círculo e a elipse compartilham o ângulo de giro
  calculado por requestAnimationFrame. O laço acumula os intervalos entre
  quadros e reinicia a referência de tempo ao voltar à aba.
- TILT_ANGLE inclina a elipse em 66 graus para gerar profundidade. A projeção
  usa X = Rx cos(θ), Y = Ry sen(θ) cos(inclinação), Z = Ry sen(θ) sen(inclinação).
  ROTATION_ANGLE gira X e Y em -15 graus para a trilha passar entre os rostos.
  Ambos os ângulos são configurados em radianos.
- SCALE_MIN e SCALE_MAX multiplicam o tamanho de cada estrela entre 0,55 e
  1,34 conforme Z. A luminosidade cresce com a aproximação. Cada estrela
  pulsa com frequência e fase próprias. A cintilação continua entre voltas.

O JavaScript atualiza transform e opacity a cada quadro. O z-index só muda
no cruzamento do plano da ilustração, passando entre 5 e 13 com a imagem
fixa em 10. Isso permite ocultar o trecho traseiro com o próprio JPEG,
sem recortar personagens ou carregar um motor 3D.

## Verificação manual

1. Confira a imagem inteira, os dois campos e as ações em retrato e paisagem.
2. Acompanhe uma estrela com aro por 30 segundos. Ela deve seguir o círculo
   e voltar ao ponto de partida. No mesmo intervalo, uma estrela da elipse
   deve passar atrás e à frente da arte. Recarregue a página com movimento
   reduzido e confirme o início sem clicar. Troque de aba e volte para
   conferir a retomada automática.
3. Percorra os controles com Tab. Teste o ícone da senha com texto fictício.
4. Use Enter no campo de senha e acione Criar conta. Confira o aviso de cada
   ação, a permanência na página e a ausência de envio de credenciais.
