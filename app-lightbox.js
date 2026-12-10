/* Screenshot lightbox for flagship app pages.
   No dependencies. Screenshots are <button class="shot"> elements
   (see generate.py); this opens them in a native <dialog>. */
(function () {
  'use strict';

  var shots = Array.prototype.slice.call(document.querySelectorAll('.screenshots .shot'));
  var dialog = document.getElementById('shot-lightbox');
  if (!shots.length || !dialog) return;

  var img = dialog.querySelector('.lightbox-img');
  var counter = dialog.querySelector('.lightbox-counter');
  var closeBtn = dialog.querySelector('.lightbox-close');
  var prevBtn = dialog.querySelector('.lightbox-prev');
  var nextBtn = dialog.querySelector('.lightbox-next');
  var current = 0;
  var lastFocused = null;

  function format(template, n, total) {
    return template.replace('{n}', String(n)).replace('{total}', String(total));
  }

  function show(index) {
    current = (index + shots.length) % shots.length;
    var shotImg = shots[current].querySelector('img');
    var full = shots[current].getAttribute('data-full') || (shotImg && shotImg.getAttribute('src')) || '';
    img.setAttribute('src', full);
    img.setAttribute('alt', (shotImg && shotImg.getAttribute('alt')) || '');
    if (counter) {
      var template = counter.getAttribute('data-template') || '{n} / {total}';
      counter.textContent = format(template, current + 1, shots.length);
    }
  }

  function open(index) {
    lastFocused = document.activeElement;
    show(index);
    if (!dialog.open) dialog.showModal();
    if (closeBtn) closeBtn.focus();
  }

  function close() {
    if (dialog.open) dialog.close();
  }

  shots.forEach(function (shot, index) {
    shot.addEventListener('click', function () { open(index); });
  });

  if (prevBtn) prevBtn.addEventListener('click', function () { show(current - 1); });
  if (nextBtn) nextBtn.addEventListener('click', function () { show(current + 1); });
  if (closeBtn) closeBtn.addEventListener('click', close);

  // Clicking the backdrop (the dialog itself, not its contents) closes it.
  dialog.addEventListener('click', function (event) {
    if (event.target === dialog) close();
  });

  dialog.addEventListener('keydown', function (event) {
    if (event.key === 'ArrowLeft') { event.preventDefault(); show(current - 1); }
    else if (event.key === 'ArrowRight') { event.preventDefault(); show(current + 1); }
  });

  // Native <dialog> already closes on Esc; restore focus to the shot that opened it.
  dialog.addEventListener('close', function () {
    if (lastFocused && lastFocused.focus) lastFocused.focus();
    lastFocused = null;
  });
})();
