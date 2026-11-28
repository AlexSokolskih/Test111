(() => {
  'use strict';

  const apiBase = 'http://127.0.0.1:8000';
  const images = new Map([
    ['margarita', 'assets/margherita.webp'],
    ['pepperoni', 'assets/pepperoni.webp'],
    ['chetyre-syra', 'assets/quattro.webp'],
    ['vetchina-i-griby', 'assets/prosciutto.webp'],
  ]);

  window.FornoMenu = {
    async loadMenu() {
      const response = await fetch(apiBase + '/api/storefront/menu');
      if (response.status !== 200) throw new Error('Не удалось загрузить меню.');
      const items = await response.json();
      return items.map(item => ({
        ...item,
        image: (typeof item.image === 'string' && item.image.trim()) || images.get(item.id) || 'assets/oven.webp',
        categories: Array.isArray(item.categories) ? item.categories : [],
      }));
    },

    async placeOrder(order) {
      const response = await fetch(apiBase + '/api/orders', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(order),
      });
      const result = await response.json();
      if (response.status !== 201) {
        const detail = Array.isArray(result.detail)
          ? result.detail.map(error => error.msg).join('. ')
          : result.detail;
        const message = detail || 'Не удалось оформить заказ.';
        throw new Error(response.status >= 500
          ? message + ' Перед повторной отправкой уточните статус заказа у пиццерии.'
          : message);
      }
      return result;
    },
  };
})();
