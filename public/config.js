// 保留的配置记录。当前下载和充值使用 index.html 中的 href 直接跳转；修改入口请在 index.html 搜索 down.html 或 cz.html。
window.CANGLAN_CONFIG = { downloadUrl: "down.html", rechargeUrl: "cz.html" };

(function () {
  // Keep the editable day value intact in storage and align its rendered parts.
  var day = document.querySelector('.stats > div:nth-child(3) strong');
  var dayText = day.firstChild;
  var parts = /^\s*(第)\s*(\d+)\s*$/.exec(dayText.nodeValue);
  if (parts) {
    var prefix = document.createElement('small');
    prefix.textContent = parts[1];
    day.insertBefore(prefix, dayText);
    dayText.nodeValue = parts[2];
    day.classList.add('merge-day');
  }
}());
