(() => {
  const tiles = [...document.querySelectorAll('.tile')];
  if (!tiles.length) return;
  const buttons = [...document.querySelectorAll('[data-filter]')];
  const search = document.getElementById('search');
  let filter = 'All';
  function update() {
    const q = search.value.trim().toLowerCase();
    let n = 0;
    tiles.forEach(tile => {
      const show = (filter === 'All' || tile.dataset.category === filter) && tile.dataset.search.includes(q);
      tile.hidden = !show;
      if (show) n++;
    });
    document.getElementById('result-count').textContent = n + (n === 1 ? ' entry' : ' entries');
    document.getElementById('empty').hidden = n !== 0;
    buttons.forEach(b => b.setAttribute('aria-pressed', String(b.dataset.filter === filter)));
  }
  buttons.forEach(b => b.addEventListener('click', () => { filter = b.dataset.filter; update(); }));
  search.addEventListener('input', update);
})();
