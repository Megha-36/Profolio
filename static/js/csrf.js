(() => {
  const token = document.querySelector('meta[name="csrf-token"]')?.content;
  if (!token || window.__cnpCsrfInstalled) return;
  window.__cnpCsrfInstalled = true;
  const originalFetch = window.fetch.bind(window);
  window.fetch = (resource, options = {}) => {
    const method = (options.method || 'GET').toUpperCase();
    if (!['GET', 'HEAD', 'OPTIONS'].includes(method)) {
      options.headers = {
        ...(options.headers || {}),
        'X-CSRF-Token': token,
      };
    }
    return originalFetch(resource, options);
  };
})();
