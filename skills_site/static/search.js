const input = document.querySelector('input[type=search]');
if (input) {
  document.addEventListener('keydown', event => {
    if (event.key === '/' && document.activeElement !== input && !event.ctrlKey && !event.metaKey) {
      event.preventDefault();
      input.focus();
    }
  });
  input.addEventListener('input', () => {
    const words = input.value.toLowerCase().trim().split(/\s+/);
    let matches = 0;
    for (const item of document.querySelectorAll('.entry')) {
      item.hidden = !words.every(word => item.textContent.toLowerCase().includes(word));
      if (!item.hidden) matches++;
    }
    document.querySelector('.count').textContent = matches;
    document.querySelector('#empty').hidden = matches > 0;
  });
}
for (const button of document.querySelectorAll('.install button')) {
  button.addEventListener('click', async () => {
    const command = button.previousElementSibling;
    try {
      await navigator.clipboard.writeText(command.textContent);
      button.textContent = 'Copied';
    } catch {
      window.getSelection().selectAllChildren(command);
      button.textContent = 'Selected';
    }
  });
}
