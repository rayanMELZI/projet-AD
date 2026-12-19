/* Liens internes (tableaux HTML calculés en Python) : navigation sans rechargement, comme dcc.Link. */
document.addEventListener('click', function (e) {
  var a = e.target.closest && e.target.closest('a');
  if (!a || e.defaultPrevented || a.target === '_blank' || e.metaKey || e.ctrlKey || e.shiftKey) return;
  var base = window.SITE_DASH_BASE || '/';
  if (a.origin !== location.origin || a.pathname.indexOf(base) !== 0 || a.pathname.indexOf(base + '_') === 0) return;
  e.preventDefault();
  history.pushState({}, '', a.href);
  window.dispatchEvent(new CustomEvent('_dashprivate_pushstate'));
});
/* Projection : flèches du clavier */
document.addEventListener('keydown', function (e) {
  if (!document.getElementById('present')) return;
  var id = (e.key === 'ArrowRight' || e.key === 'PageDown') ? 'p-next' : (e.key === 'ArrowLeft' || e.key === 'PageUp') ? 'p-prev' : e.key === 'Escape' ? 'p-close' : null;
  if (id) { var b = document.getElementById(id); if (b) { e.preventDefault(); b.click(); } }
});
