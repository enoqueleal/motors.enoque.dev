// Home: filtros básicos sobre os cartões (data-* escritos pelo tools/gerar.py), filtros na URL e eventos do GA4.
// Sem JavaScript, o formulário continua com o atributo hidden e todos os cartões aparecem.
(function () {
  var form = document.querySelector('form.filtros');
  var cards = Array.prototype.slice.call(document.querySelectorAll('.cartao'));
  if (!form || !cards.length) return;

  function track(name, params) { if (typeof window.gtag === 'function') window.gtag('event', name, params || {}); }
  function norm(t) { return (t || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/\s+/g, ' ').trim(); }

  var campos = ['q', 'marca', 'modelo', 'ano_de', 'ano_ate', 'km_max', 'cambio'];
  var el = {};
  campos.forEach(function (c) { el[c] = form.elements[c]; });
  var contador = document.querySelector('[data-contador]');
  var vazio = document.querySelector('.vazio');
  var limpar = document.querySelectorAll('[data-limpar]');
  var opcoesModelo = Array.prototype.slice.call(el.modelo.options).filter(function (o) { return o.value; });

  // Modelos: só os da marca escolhida
  function atualizarModelos() {
    var marca = el.marca.value;
    opcoesModelo.forEach(function (o) {
      var ok = !marca || o.getAttribute('data-marca') === marca;
      o.hidden = !ok; o.disabled = !ok;
    });
    if (el.modelo.value && el.modelo.selectedOptions[0].disabled) el.modelo.value = '';
  }

  function valores() {
    var v = {};
    campos.forEach(function (c) { v[c] = (el[c].value || '').trim(); });
    return v;
  }

  function aplicar() {
    var v = valores(), q = norm(v.q), n = 0;
    cards.forEach(function (card) {
      var d = card.dataset, ano = +d.ano, km = +d.km;
      var ok = (!q || q.split(' ').every(function (p) { return d.texto.indexOf(p) !== -1; })) &&
        (!v.marca || d.marca === v.marca) &&
        (!v.modelo || d.modelo === v.modelo) &&
        (!v.ano_de || ano >= +v.ano_de) &&
        (!v.ano_ate || ano <= +v.ano_ate) &&
        (!v.km_max || km <= +v.km_max) &&
        (!v.cambio || d.cambio === v.cambio);
      card.hidden = !ok;
      if (ok) n++;
    });
    contador.textContent = n === 1 ? '1 carro' : n + ' carros';
    vazio.hidden = n !== 0;
    var algum = campos.some(function (c) { return v[c]; });
    limpar.forEach(function (b) { if (!b.closest('.vazio')) b.hidden = !algum; });
    return v;
  }

  // Filtros na URL, para compartilhar a busca. Limpar remove a query string.
  function gravarUrl(v) {
    var p = new URLSearchParams();
    campos.forEach(function (c) { if (v[c]) p.set(c, v[c]); });
    var qs = p.toString();
    history.replaceState(null, '', location.pathname + (qs ? '?' + qs : '') + location.hash);
  }

  function lerUrl() {
    var p = new URLSearchParams(location.search);
    campos.forEach(function (c) {
      var val = p.get(c);
      if (val === null) return;
      if (el[c].tagName === 'SELECT' && !Array.prototype.some.call(el[c].options, function (o) { return o.value === val; })) return;
      el[c].value = val;
    });
  }

  // GA4: só os nomes dos filtros usados (nunca o texto digitado na busca)
  var ultimoEvento = '';
  function registrar(v) {
    var usados = campos.filter(function (c) { return v[c]; }).map(function (c) { return c === 'q' ? 'busca' : c; }).join(',');
    if (!usados || usados === ultimoEvento) return;
    ultimoEvento = usados;
    track('filtrar', { filtros: usados });
  }

  var espera = null;
  function mudou(e) {
    if (e && e.target === el.marca) atualizarModelos();
    var v = aplicar(); gravarUrl(v);
    clearTimeout(espera);
    espera = setTimeout(function () { registrar(v); }, e && e.target === el.q ? 1000 : 0);
  }

  form.addEventListener('input', mudou);
  form.addEventListener('change', mudou);
  form.addEventListener('submit', function (e) { e.preventDefault(); mudou(); });
  limpar.forEach(function (b) {
    b.addEventListener('click', function () {
      form.reset(); atualizarModelos(); aplicar(); gravarUrl({}); ultimoEvento = '';
      el.q.focus();
    });
  });

  cards.forEach(function (card) {
    card.querySelector('a').addEventListener('click', function () { track('ver_carro', { carro: card.dataset.carro }); });
  });

  lerUrl(); atualizarModelos(); aplicar();
  form.hidden = false;
  document.querySelector('.resultado').hidden = false;
})();
