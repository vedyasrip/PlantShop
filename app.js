const plantGrid = document.querySelector('#plantGrid');
const cartButton = document.querySelector('#cartButton');
const closeCart = document.querySelector('#closeCart');
const cartPanel = document.querySelector('#cartPanel');
const scrim = document.querySelector('#scrim');
const cartCount = document.querySelector('#cartCount');
const cartItems = document.querySelector('#cartItems');
const cartTotal = document.querySelector('#cartTotal');
const checkoutButton = document.querySelector('#checkoutButton');
const checkoutMessage = document.querySelector('#checkoutMessage');
const menuToggle = document.querySelector('#menuToggle');
const navLinks = document.querySelector('#navLinks');

let plants = [];
let cart = [];

const money = (value) => new Intl.NumberFormat('en-US', {
  style: 'currency',
  currency: 'USD'
}).format(value);

function openCart() {
  cartPanel.classList.add('open');
  cartPanel.setAttribute('aria-hidden', 'false');
  scrim.hidden = false;
}

function closeCartPanel() {
  cartPanel.classList.remove('open');
  cartPanel.setAttribute('aria-hidden', 'true');
  scrim.hidden = true;
}

function renderPlants() {
  plantGrid.innerHTML = plants.map((plant) => `
    <article class="plant-card">
      <div class="plant-image-wrap">
        <img src="${plant.image_url}" alt="${plant.name}" loading="lazy">
        <div class="plant-badge">
          <div>
            <h3>${plant.name}</h3>
            <p>${plant.light}</p>
          </div>
          <span class="price">${money(plant.price)}</span>
        </div>
      </div>
      <div class="plant-body">
        <span>${plant.size}</span>
        <button class="add-button" type="button" data-id="${plant.id}">Add to cart</button>
      </div>
    </article>
  `).join('');
}

function renderCart() {
  const grouped = cart.reduce((items, plant) => {
    items[plant.id] = items[plant.id] || { ...plant, quantity: 0 };
    items[plant.id].quantity += 1;
    return items;
  }, {});
  const lines = Object.values(grouped);
  const total = cart.reduce((sum, plant) => sum + plant.price, 0);

  cartCount.textContent = cart.length;
  cartTotal.textContent = money(total);
  checkoutButton.disabled = cart.length === 0;
  cartItems.innerHTML = lines.length ? lines.map((item) => `
    <div class="cart-line">
      <div>
        <h3>${item.name}</h3>
        <p>${item.quantity} × ${money(item.price)}</p>
      </div>
      <button type="button" data-remove="${item.id}">Remove</button>
    </div>
  `).join('') : '<p class="loading">Your cart is empty.</p>';
}

async function loadPlants() {
  try {
    const response = await fetch('/api/plants');
    if (!response.ok) throw new Error('Unable to load plants');
    plants = await response.json();
    renderPlants();
  } catch (error) {
    plantGrid.innerHTML = '<p class="loading">Plant list could not load. Start the backend server and refresh.</p>';
  }
}

plantGrid.addEventListener('click', (event) => {
  const button = event.target.closest('[data-id]');
  if (!button) return;
  const plant = plants.find((item) => item.id === Number(button.dataset.id));
  if (!plant) return;
  cart.push(plant);
  checkoutMessage.textContent = '';
  renderCart();
  openCart();
});

cartItems.addEventListener('click', (event) => {
  const button = event.target.closest('[data-remove]');
  if (!button) return;
  const removeId = Number(button.dataset.remove);
  const index = cart.findIndex((item) => item.id === removeId);
  if (index >= 0) cart.splice(index, 1);
  renderCart();
});

checkoutButton.addEventListener('click', async () => {
  if (!cart.length) return;
  checkoutButton.disabled = true;
  checkoutMessage.textContent = 'Sending order...';
  try {
    const response = await fetch('/api/checkout', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ items: cart.map((plant) => plant.id) })
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || 'Checkout failed');
    cart = [];
    renderCart();
    checkoutMessage.textContent = `Order #${result.order_id} received. Total ${money(result.total)}.`;
  } catch (error) {
    checkoutMessage.textContent = error.message;
  } finally {
    checkoutButton.disabled = cart.length === 0;
  }
});

cartButton.addEventListener('click', openCart);
closeCart.addEventListener('click', closeCartPanel);
scrim.addEventListener('click', closeCartPanel);
menuToggle.addEventListener('click', () => {
  const isOpen = navLinks.classList.toggle('open');
  menuToggle.setAttribute('aria-expanded', String(isOpen));
});

loadPlants();
renderCart();
