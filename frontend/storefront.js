(() => {
  'use strict';

  const cards = document.querySelector('#cards');
  const filters = document.querySelector('.filters');
  const cartDialog = document.querySelector('#cart');
  const cartItems = document.querySelector('#cart-items');
  const cartTrigger = document.querySelector('.cart-trigger');
  const menuMessage = document.querySelector('#menu-message');
  const retry = document.querySelector('#retry');
  const announcement = document.querySelector('#announcement');
  const cartAnnouncement = document.querySelector('#cart-announcement');
  const form = document.querySelector('#checkout');
  const receipt = document.querySelector('#receipt');
  const checkoutError = document.querySelector('#checkout-error');
  let submitting = false;
  const cart = new Map();
  const prices = new Intl.NumberFormat('ru-RU', { maximumFractionDigits: 2 });
  let menu = [];
  let category = 'all';

  function money(kopecks) {
    return prices.format(kopecks / 100) + ' ₽';
  }

  function makeElement(tag, className, text) {
    const element = document.createElement(tag);
    element.className = className;
    if (text !== undefined) element.textContent = text;
    return element;
  }

  function icon(name) {
    const ns = 'http://www.w3.org/2000/svg';
    const svg = document.createElementNS(ns, 'svg');
    svg.setAttribute('class', 'icon');
    svg.setAttribute('aria-hidden', 'true');
    const use = document.createElementNS(ns, 'use');
    use.setAttribute('href', '#i-' + name);
    svg.append(use);
    return svg;
  }

  function quantityButton(item, action, label, symbol) {
    const button = document.createElement('button');
    button.type = 'button';
    button.dataset.item = item.id;
    button.dataset.action = action;
    if (action === 'add' && cart.get(item.id) >= 20) {
      button.disabled = true;
      button.title = 'До 20 штук одной пиццы';
    }
    button.setAttribute('aria-label', label + ': ' + item.name);
    button.append(icon(symbol));
    return button;
  }

  function quantityControl(item) {
    const quantity = cart.get(item.id) || 0;
    if (!quantity) {
      const add = quantityButton(item, 'add', 'В корзину', 'plus');
      add.className = 'add';
      add.append(makeElement('span', '', 'В корзину'));
      return add;
    }
    const stepper = makeElement('div', 'stepper');
    stepper.append(
      quantityButton(item, 'remove', 'Убрать одну', 'minus'),
      makeElement('span', '', String(quantity)),
      quantityButton(item, 'add', 'Добавить одну', 'plus')
    );
    return stepper;
  }

  function showMenuMessage(message, canRetry = false) {
    menuMessage.hidden = !message;
    menuMessage.querySelector('p').textContent = message;
    retry.hidden = !canRetry;
    if (message) announcement.textContent = message;
  }

  function renderCards() {
    const template = document.querySelector('#pizza-card');
    const visible = menu.filter(item => category === 'all' || item.categories.includes(category));
    cards.replaceChildren();
    for (const item of visible) {
      const fragment = template.content.cloneNode(true);
      const card = fragment.querySelector('.card');
      card.dataset.item = item.id;
      card.querySelector('img').src = item.image;
      card.querySelector('h3').textContent = item.name;
      card.querySelector('.card-size').textContent = item.diameterCm + ' см';
      card.querySelector('.ingredients').textContent = item.ingredients;
      card.querySelector('.price').textContent = money(item.priceKopecks);
      card.querySelector('.quantity').append(quantityControl(item));
      cards.append(fragment);
    }
    showMenuMessage(visible.length ? '' : 'В этой категории пока нет пиццы.');
    return visible.length;
  }

  function renderCart() {
    cartItems.replaceChildren();
    let total = 0;
    let count = 0;
    for (const item of menu) {
      const quantity = cart.get(item.id);
      if (!quantity) continue;
      count += quantity;
      total += item.priceKopecks * quantity;
      const row = makeElement('div', 'cart-line');
      const image = document.createElement('img');
      image.src = item.image;
      image.alt = '';
      const description = document.createElement('div');
      description.append(
        makeElement('h3', 'line-name', item.name),
        makeElement('p', 'line-size', item.diameterCm + ' см'),
        makeElement('strong', 'line-price', money(item.priceKopecks * quantity))
      );
      row.append(image, description, quantityControl(item));
      cartItems.append(row);
    }
    if (!count && receipt.hidden) {
      const empty = makeElement('div', 'cart-empty');
      empty.append(icon('shopping-bag'), makeElement('h3', '', 'Пока пусто'), makeElement('p', '', 'Выберите пиццу в меню.'));
      cartItems.append(empty);
    }
    cartTrigger.querySelector('.count').textContent = String(count);
    cartTrigger.setAttribute('aria-label', 'Корзина, количество пицц: ' + count);
    document.querySelector('.cart-summary').hidden = !count;
    document.querySelector('#cart-total').textContent = money(total);
  }

  function changeQuantity(event) {
    const button = event.target.closest('button[data-action]');
    if (!button || submitting) return;
    const { item: id, action } = button.dataset;
    const item = menu.find(product => product.id === id);
    if (!item) return;
    const next = (cart.get(id) || 0) + (action === 'add' ? 1 : -1);
    if (action === 'add' && !cart.has(id) && cart.size >= 30) {
      showMenuMessage('В один заказ можно добавить до 30 разных пицц.');
      return;
    }
    if (cards.childElementCount) showMenuMessage('');
    receipt.hidden = true;
    checkoutError.textContent = '';
    if (next > 0) cart.set(id, next);
    else cart.delete(id);

    const card = Array.from(cards.children).find(element => element.dataset.item === id);
    if (card) card.querySelector('.quantity').replaceChildren(quantityControl(item));
    renderCart();
    const status = cartDialog.open ? cartAnnouncement : announcement;
    status.textContent = item.name + ', в корзине: ' + next;

    // После замены кнопок возвращаем фокус в тот же элемент управления.
    const region = cartDialog.open ? cartItems : card;
    const buttons = Array.from(region.querySelectorAll('button:not(:disabled)'));
    const focusTarget = buttons.find(element => element.dataset.item === id && element.dataset.action === action)
      || buttons.find(element => element.dataset.item === id) || buttons[0] || cartDialog.querySelector('.close');
    focusTarget.focus({ preventScroll: true });
  }

  function updateDelivery() {
    const delivery = form.elements.delivery_type.value === 'delivery';
    document.querySelector('#address-field').hidden = !delivery;
    form.elements.address.disabled = !delivery;
    form.elements.address.required = delivery;
  }

  form.elements.delivery_type.addEventListener('change', updateDelivery);
  form.addEventListener('submit', async event => {
    event.preventDefault();
    if (submitting || !cart.size) return;
    for (const field of [form.elements.customer_name, form.elements.address, form.elements.phone]) {
      field.value = field.value.trim();
    }
    if (!form.reportValidity()) return;
    if (form.elements.customer_name.value.length < 2) {
      checkoutError.textContent = 'Введите имя длиной от двух символов.';
      form.elements.customer_name.focus();
      return;
    }
    const fields = form.elements;
    const order = {
      customer_name: fields.customer_name.value,
      phone: fields.phone.value,
      delivery_type: fields.delivery_type.value,
      address: fields.address.disabled ? null : fields.address.value,
      comment: fields.comment.value.trim() || null,
      items: menu.filter(item => cart.has(item.id)).map(item => ({
        product_id: item.productId,
        variant_id: item.variantId,
        quantity: cart.get(item.id),
        extra_ids: [],
      })),
    };
    submitting = true;
    const submitButton = form.querySelector('[type="submit"]');
    form.querySelector('fieldset').disabled = true;
    submitButton.textContent = 'Отправляем…';
    checkoutError.textContent = '';
    try {
      const result = await window.FornoMenu.placeOrder(order);
      receipt.textContent = 'Заказ № ' + result.public_id + '. ' + result.status_label + '. Итого: ' + prices.format(result.total) + ' ₽.';
      receipt.hidden = false;
      cart.clear();
      form.reset();
      updateDelivery();
      renderCart();
      renderCards();
      if (cartDialog.open) receipt.focus();
      else announcement.textContent = receipt.textContent;
    } catch (error) {
      checkoutError.textContent = error instanceof TypeError || error instanceof SyntaxError
        ? 'Подтверждение не получено. Перед повторной отправкой уточните статус заказа у пиццерии.'
        : error.message;
    } finally {
      submitting = false;
      form.querySelector('fieldset').disabled = false;
      submitButton.textContent = 'Оформить заказ';
    }
  });

  async function loadMenu() {
    filters.querySelectorAll('button').forEach(button => { button.disabled = true; });
    showMenuMessage('Загружаем меню…');
    try {
      menu = await window.FornoMenu.loadMenu();
      const count = renderCards();
      if (count) announcement.textContent = 'Пицц в меню: ' + count;
      filters.querySelectorAll('button').forEach(button => { button.disabled = false; });
    } catch {
      menu = [];
      cards.replaceChildren();
      showMenuMessage('Не удалось загрузить меню.', true);
    }
  }

  filters.addEventListener('click', event => {
    const selected = event.target.closest('button[data-filter]');
    if (!selected) return;
    category = selected.dataset.filter;
    for (const button of filters.querySelectorAll('button')) {
      button.setAttribute('aria-pressed', String(button === selected));
    }
    announcement.textContent = 'Пицц в категории: ' + renderCards();
  });
  for (const region of [cards, cartItems]) region.addEventListener('click', changeQuantity);
  document.querySelectorAll('[data-open]').forEach(button => {
    button.addEventListener('click', () => document.getElementById(button.dataset.open).showModal());
  });
  document.querySelectorAll('dialog').forEach(dialog => {
    dialog.querySelector('.close').addEventListener('click', () => dialog.close());
    dialog.querySelector('.back-to-menu').addEventListener('click', () => {
      dialog.close();
      document.querySelector('#menu-title').focus({ preventScroll: true });
      document.querySelector('#menu').scrollIntoView();
    });
    dialog.addEventListener('click', event => {
      if (event.target !== dialog) return;
      const rect = dialog.getBoundingClientRect();
      if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) {
        dialog.close();
      }
    });
  });
  retry.addEventListener('click', () => {
    document.querySelector('#menu-title').focus({ preventScroll: true });
    loadMenu();
  });
  renderCart();
  loadMenu();
})();
