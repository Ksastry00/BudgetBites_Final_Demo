(() => {
  const select = document.getElementById('harvest-filter');
  if (!select) return;
  select.addEventListener('change', () => {
    document.querySelectorAll('[data-harvest-category]').forEach(card => {
      card.hidden = select.value !== 'all' && card.dataset.harvestCategory !== select.value;
    });
  });
})();
