// Página de detalhe do carro: galeria, vídeo, compartilhamento e eventos do GA4.
// Dados do carro em <body data-carro data-titulo data-cidade data-story-*>, escritos pelo tools/gerar.py.
  (function () {
    var links = Array.prototype.slice.call(document.querySelectorAll('.gallery a'));
    var lb = document.getElementById('lb');
    if (!lb || !lb.showModal) return;
    var img = lb.querySelector('img'), cap = lb.querySelector('.cap'), i = 0;
    function show(n) {
      i = (n + links.length) % links.length;
      var a = links[i], alt = a.querySelector('img').alt;
      img.src = a.getAttribute('href'); img.alt = alt;
      cap.textContent = (i + 1) + ' / ' + links.length + ' · ' + alt;
    }
    links.forEach(function (a, n) {
      a.addEventListener('click', function (e) { e.preventDefault(); show(n); lb.showModal(); });
    });
    lb.querySelector('.close').onclick = function () { lb.close(); };
    lb.querySelector('.prev').onclick = function () { show(i - 1); };
    lb.querySelector('.next').onclick = function () { show(i + 1); };
    lb.addEventListener('click', function (e) { if (e.target === lb || e.target.classList.contains('stage')) lb.close(); });
    document.addEventListener('keydown', function (e) {
      if (!lb.open) return;
      if (e.key === 'ArrowLeft') show(i - 1);
      if (e.key === 'ArrowRight') show(i + 1);
    });
    var x0 = null;
    lb.addEventListener('touchstart', function (e) { x0 = e.touches[0].clientX; }, { passive: true });
    lb.addEventListener('touchend', function (e) {
      if (x0 === null) return;
      var dx = e.changedTouches[0].clientX - x0;
      if (Math.abs(dx) > 40) show(i + (dx < 0 ? 1 : -1));
      x0 = null;
    });
  })();
  (function () {
    var dados = document.body.dataset;
    var carro = dados.carro || '';
    function track(name, params) {
      params = params || {}; params.carro = carro;
      if (typeof window.gtag === 'function') window.gtag('event', name, params);
    }

    // Cliques no WhatsApp de contato, fotos abertas
    document.addEventListener('click', function (e) {
      var a = e.target.closest && e.target.closest('a');
      if (!a) return;
      var href = a.getAttribute('href') || '';
      if (/wa\.me\/\d/.test(href)) track('clique_whatsapp', { posicao: a.classList.contains('float-wa') ? 'flutuante' : (a.closest('#contato') ? 'contato' : 'topo') });
      if (a.closest('.gallery')) track('abrir_foto', { foto: (a.querySelector('img') || {}).alt || '' });
      if (a.classList.contains('laudo-img')) track('abrir_laudo');
    });

    // Vídeo: capa com play, capítulos e métricas
    (function () {
      var v = document.getElementById('carro-video');
      if (!v) return;
      var cover = document.querySelector('.video-play');
      var chs = document.querySelectorAll('.chapters [data-t]');
      var started = false, half = false;
      function start(t) {
        if (typeof t === 'number') {
          if (v.readyState < 1) v.addEventListener('loadedmetadata', function f() { v.removeEventListener('loadedmetadata', f); v.currentTime = t; }, { once: true });
          else v.currentTime = t;
        }
        v.controls = true; if (cover) cover.hidden = true;
        var p = v.play(); if (p && p.catch) p.catch(function () {});
      }
      if (cover) cover.addEventListener('click', function () { start(); });
      chs.forEach(function (b) {
        b.addEventListener('click', function () {
          var t = +b.getAttribute('data-t');
          track('video_capitulo', { capitulo: b.querySelector('strong').textContent, segundo: t });
          start(t);
          var r = v.getBoundingClientRect();
          if (r.top < 0 || r.bottom > innerHeight) v.scrollIntoView({ behavior: 'smooth', block: 'center' });
        });
      });
      v.addEventListener('play', function () { if (!started) { started = true; track('video_play'); } });
      v.addEventListener('timeupdate', function () {
        var t = v.currentTime, cur = null;
        chs.forEach(function (b) { if (+b.getAttribute('data-t') <= t + 0.3) cur = b; });
        chs.forEach(function (b) { b.setAttribute('aria-current', b === cur ? 'true' : 'false'); });
        if (!half && v.duration && t / v.duration >= 0.5) { half = true; track('video_50'); }
      });
      v.addEventListener('ended', function () { track('video_completo'); });
    })();

    var dlg = document.getElementById('share');
    var openers = document.querySelectorAll('[data-share-open]');
    if (!dlg || !dlg.showModal) { openers.forEach(function (b) { b.hidden = true; }); return; }

    var canon = document.querySelector('link[rel=canonical]');
    var url = canon ? canon.href : location.href.split('#')[0];
    function link(src, med) { return url + '?utm_source=' + src + '&utm_medium=' + med + '&utm_campaign=anuncio'; }
    var city = dados.cidade || '';
    var titulo = (dados.titulo || document.title) + ' à venda';
    var msg = titulo + '\n' + link('whatsapp', 'conversa');

    var preview = dlg.querySelector('.story-preview');
    var status = dlg.querySelector('.share-status');
    var storyBtns = dlg.querySelectorAll('[data-story]');
    var dl = dlg.querySelector('[data-download]');
    var nomeArquivo = (carro || 'carro') + '-a-venda.jpg';
    dl.setAttribute('download', nomeArquivo);
    dlg.querySelector('[data-wa-link]').href = 'https://wa.me/?text=' + encodeURIComponent(msg);

    var file = null, blobUrl = null;

    function loadImg(src) {
      return new Promise(function (res, rej) { var i = new Image(); i.onload = function () { res(i); }; i.onerror = rej; i.src = src; });
    }
    function fit(ctx, text, max, size, weight) {
      do { ctx.font = weight + ' ' + size + 'px -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif'; size -= 2; }
      while (ctx.measureText(text).width > max && size > 20);
    }
    function makeStory() {
      return loadImg(dados.storyImagem).then(function (img) {
        var W = 1080, H = 1920, c = document.createElement('canvas'); c.width = W; c.height = H;
        var x = c.getContext('2d');
        x.fillStyle = '#0d0d0f'; x.fillRect(0, 0, W, H);
        // foto ocupando o topo, deslocada para cima para centralizar o carro
        var ph = 1300, off = -110, s = W / img.width, dw = W, dh = img.height * s;
        x.drawImage(img, 0, off, dw, dh);
        var g = x.createLinearGradient(0, 1020, 0, ph);
        g.addColorStop(0, 'rgba(13,13,15,0)'); g.addColorStop(1, 'rgba(13,13,15,1)');
        x.fillStyle = g; x.fillRect(0, 1020, W, ph - 1020 + 2);
        x.fillStyle = '#0d0d0f'; x.fillRect(0, ph, W, H - ph);
        x.textBaseline = 'alphabetic'; x.textAlign = 'center'; var M = W - 144;
        var eb = 'À VENDA' + (city ? ' · ' + city.toUpperCase() : '');
        x.fillStyle = '#e5262b'; fit(x, eb, M, 40, '700'); x.fillText(eb, W / 2, 1365);
        x.fillStyle = '#f2f2f4'; fit(x, dados.storyTitulo, M, 112, '800'); x.fillText(dados.storyTitulo, W / 2, 1470);
        x.fillStyle = '#d4d4d8'; fit(x, dados.storyLinha, M, 54, '600'); x.fillText(dados.storyLinha, W / 2, 1560);
        return new Promise(function (res) { c.toBlob(res, 'image/jpeg', 0.9); });
      });
    }

    function ready(blob) {
      file = new File([blob], nomeArquivo, { type: 'image/jpeg' });
      blobUrl = URL.createObjectURL(blob);
      preview.src = blobUrl; dl.href = blobUrl;
      storyBtns.forEach(function (b) { b.disabled = false; });
      var canFiles = navigator.canShare && navigator.canShare({ files: [file] });
      status.textContent = canFiles
        ? 'Escolha como compartilhar. Nas opções com imagem, o link é copiado para você colar.'
        : 'Neste aparelho não dá para enviar a imagem direto ao Story. Salve a imagem (toque e segure, ou use o botão abaixo) e poste pelo app.';
    }

    openers.forEach(function (b) {
      b.addEventListener('click', function () {
        dlg.showModal(); track('abrir_compartilhar');
        if (!file) { status.textContent = 'Gerando a imagem…'; makeStory().then(ready).catch(function () { status.textContent = 'Não foi possível gerar a imagem. Use o link abaixo.'; }); }
      });
    });

    function copy(u) { try { if (navigator.clipboard) navigator.clipboard.writeText(u || url); } catch (e) {} }

    storyBtns.forEach(function (b) {
      b.addEventListener('click', function () {
        var dest = b.getAttribute('data-story');
        track('share', { method: dest, content_type: 'imagem_story' });
        copy(dest === 'instagram_story' ? link('instagram', 'story') : link('whatsapp', 'status_imagem'));
        if (file && navigator.canShare && navigator.canShare({ files: [file] })) {
          navigator.share({ files: [file] }).catch(function () {});
        } else {
          dl.click();
        }
      });
    });

    dlg.querySelector('[data-status-link]').addEventListener('click', function () {
      track('share', { method: 'whatsapp_status_link', content_type: 'link' });
      if (navigator.share) {
        navigator.share({ text: titulo, url: link('whatsapp', 'status') }).catch(function () {});
      } else {
        copy(link('whatsapp', 'status'));
        status.textContent = 'Link copiado. No celular, abra o WhatsApp → Status → texto e cole o link.';
      }
    });
    dlg.querySelector('[data-wa-link]').addEventListener('click', function () { track('share', { method: 'whatsapp_link', content_type: 'link' }); });
    dlg.querySelector('[data-copy]').addEventListener('click', function (e) {
      copy(link('link', 'copiado')); track('share', { method: 'copiar_link', content_type: 'link' });
      e.currentTarget.textContent = 'Link copiado!';
    });
    var more = dlg.querySelector('[data-native]');
    if (navigator.share) {
      more.addEventListener('click', function () {
        track('share', { method: 'menu_do_celular', content_type: 'link' });
        navigator.share({ title: document.title, text: titulo, url: link('compartilhar', 'menu') }).catch(function () {});
      });
    } else { more.hidden = true; }
    dl.addEventListener('click', function () { track('share', { method: 'baixar_imagem', content_type: 'imagem_story' }); });
    dlg.querySelector('.share-close').addEventListener('click', function () { dlg.close(); });
    dlg.addEventListener('click', function (e) { if (e.target === dlg) dlg.close(); });
  })();
