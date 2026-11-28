// Источник данных витрины. При подключении API замените тело loadMenu.
window.FornoMenu = {
  async loadMenu() {
    return [
      {
        id: 'margherita',
        name: 'Маргарита',
        ingredients: 'Томаты, моцарелла, свежий базилик и оливковое масло',
        categories: ['vegetarian'],
        diameterCm: 30,
        priceKopecks: 59000,
        image: 'assets/margherita.webp',
      },
      {
        id: 'pepperoni',
        name: 'Пепперони',
        ingredients: 'Пикантная пепперони, моцарелла и томатный соус',
        categories: ['meat'],
        diameterCm: 30,
        priceKopecks: 69000,
        image: 'assets/pepperoni.webp',
      },
      {
        id: 'quattro',
        name: 'Четыре сыра',
        ingredients: 'Моцарелла, горгонзола, пармезан и проволоне',
        categories: ['cheese', 'vegetarian'],
        diameterCm: 30,
        priceKopecks: 75000,
        image: 'assets/quattro.webp',
      },
      {
        id: 'prosciutto',
        name: 'Ветчина и грибы',
        ingredients: 'Итальянская ветчина, шампиньоны, моцарелла и томаты',
        categories: ['meat'],
        diameterCm: 30,
        priceKopecks: 72000,
        image: 'assets/prosciutto.webp',
      },
    ];
  },
};
