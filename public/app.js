// 装备名称、介绍、图片路径：直接修改下面的 classes。
var classes = [
  {
    name: "战士装备",
    desc: "重甲在身，利刃在手。以一往无前的身影，迎接下一场战斗。",
    src: "assets/zb_1.png",
  },
  {
    name: "法师装备",
    desc: "法杖凝聚力量，烈焰照亮征途。在熟悉的复古世界，书写自己的战斗篇章。",
    src: "assets/zb_2.png",
  },
  {
    name: "道士装备",
    desc: "道法相随，剑指远方。在探索与历练之间，寻找属于自己的成长之路。",
    src: "assets/zb_3.png",
  },
];

/* ==================== 通用交互：使用 ES5 语法兼容旧浏览器 ==================== */
(function () {
  'use strict';
  function $(s) { return document.querySelector(s); }
  function each(s, action) {
    var list = typeof s === 'string' ? document.querySelectorAll(s) : s;
    for (var i = 0; i < list.length; i++) action(list[i], i);
  }
  var selected = 0, previousFocus = null;
  var overlay = $('#lightbox'), panel = $('.lightbox-panel');
  var closeButton = overlay.querySelector('.dialog-close');
  var tabs = document.querySelectorAll('[data-class]');
  var nav = document.querySelectorAll('nav a');
  if (!(window.CSS && window.CSS.supports && window.CSS.supports('display', 'grid'))) {
    document.documentElement.classList.add('no-grid');
  }
  function selectClass(index) {
    selected = index;
    var item = classes[index];
    $('#class-name').textContent = item.name;
    $('#class-desc').textContent = item.desc;
    $('#gear-image').src = item.src;
    $('#gear-image').alt = item.name + '原图';
    $('#gear-open').setAttribute('aria-label', '放大' + item.name + '原图');
    $('#gear-panel').setAttribute('aria-labelledby', 'tab-' + index);
    $('.gear-corner').textContent = 'EQUIPMENT / 0' + (index + 1);
    each(tabs, function (button, i) {
      button.setAttribute('aria-selected', i === index ? 'true' : 'false');
      button.tabIndex = i === index ? 0 : -1;
    });
  }
  each(tabs, function (button, index) {
    button.addEventListener('click', function () { selectClass(index); });
    button.addEventListener('keydown', function (event) {
      var next, key = event.keyCode;
      if (key === 39 || key === 40) next = (index + 1) % classes.length;
      if (key === 37 || key === 38) next = (index + classes.length - 1) % classes.length;
      if (key === 36) next = 0;
      if (key === 35) next = classes.length - 1;
      if (next !== undefined) { event.preventDefault(); selectClass(next); tabs[next].focus(); }
    });
  });
  function openImage(src, title) {
    previousFocus = document.activeElement;
    $('#lightbox-img').src = src;
    $('#lightbox-img').alt = title;
    $('#lightbox-title').textContent = title;
    overlay.classList.add('is-open');
    overlay.setAttribute('aria-hidden', 'false');
    document.body.classList.add('lightbox-open');
    closeButton.focus();
  }
  function closeImage() {
    overlay.classList.remove('is-open');
    overlay.setAttribute('aria-hidden', 'true');
    document.body.classList.remove('lightbox-open');
    if (previousFocus && previousFocus.focus) previousFocus.focus();
  }
  $('#gear-open').addEventListener('click', function () { openImage(classes[selected].src, classes[selected].name); });
  each('[data-image]', function (button) {
    button.addEventListener('click', function () { openImage(button.getAttribute('data-image'), button.getAttribute('data-title')); });
  });
  closeButton.addEventListener('click', closeImage);
  overlay.addEventListener('click', function (event) { if (event.target === overlay) closeImage(); });
  document.addEventListener('keydown', function (event) {
    if (!overlay.classList.contains('is-open')) return;
    if (event.keyCode === 27) { event.preventDefault(); closeImage(); }
    if (event.keyCode === 9) { event.preventDefault(); closeButton.focus(); }
  });
  document.addEventListener('focusin', function (event) {
    if (overlay.classList.contains('is-open') && !panel.contains(event.target)) closeButton.focus();
  });
  var menu = $('.menu-toggle');
  menu.addEventListener('click', function () {
    var bar = $('.topbar'), open = !bar.classList.contains('menu-open');
    if (open) bar.classList.add('menu-open'); else bar.classList.remove('menu-open');
    menu.setAttribute('aria-expanded', open ? 'true' : 'false');
  });
  each(nav, function (link) {
    link.addEventListener('click', function () {
      $('.topbar').classList.remove('menu-open'); menu.setAttribute('aria-expanded', 'false');
    });
  });
  // 旧浏览器缺少 details 时，仍可用鼠标和键盘展开常见问题。
  if (!('open' in document.createElement('details'))) {
    each('.faq details', function (details) {
      details.classList.add('legacy-details');
      var summary = details.querySelector('summary');
      summary.setAttribute('role', 'button'); summary.tabIndex = 0;
      summary.setAttribute('aria-expanded', details.hasAttribute('open') ? 'true' : 'false');
      function toggle() {
        var open = !details.hasAttribute('open');
        if (open) details.setAttribute('open', ''); else details.removeAttribute('open');
        summary.setAttribute('aria-expanded', open ? 'true' : 'false');
      }
      summary.addEventListener('click', toggle);
      summary.addEventListener('keydown', function (event) {
        if (event.keyCode === 13 || event.keyCode === 32) { event.preventDefault(); toggle(); }
      });
    });
  }
  function highlight(id) {
    each(nav, function (link) {
      if (link.hash === '#' + id) link.classList.add('active'); else link.classList.remove('active');
    });
  }
  // 缺少滚动观察器时降级为普通 scroll 事件，不影响装备切换等主要功能。
  if ('IntersectionObserver' in window) {
    var observer = new window.IntersectionObserver(function (entries) {
      each(entries, function (entry) { if (entry.isIntersecting) highlight(entry.target.id); });
    }, { rootMargin: '-15% 0px -65% 0px' });
    each('main section[id]', function (section) { observer.observe(section); });
  } else {
    var pending = false;
    window.addEventListener('scroll', function () {
      if (pending) return;
      pending = true;
      window.setTimeout(function () {
        var id = 'home';
        each('main section[id]', function (section) { if (section.getBoundingClientRect().top < 160) id = section.id; });
        highlight(id); pending = false;
      }, 120);
    });
  }
}());

