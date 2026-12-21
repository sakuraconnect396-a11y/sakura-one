export function renderParentAccessHelp(root, openInvite) {
  const title = document.createElement('h4');
  title.textContent = '表示できるお子さんがいません';
  const guide = document.createElement('p');
  guide.textContent = 'コーチから保護者用の招待コードを受け取っている方は、このアカウントのままコードを入力してください。コードがない方や、以前は表示できた方は、コーチにご確認ください。';
  const action = document.createElement('button');
  action.type = 'button';
  action.className = 'soft';
  action.style.minHeight = '44px';
  action.textContent = '招待コードの入力へ';
  action.addEventListener('click', openInvite);
  root.replaceChildren(title, guide, action);
}
