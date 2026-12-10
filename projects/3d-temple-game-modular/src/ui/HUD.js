export class HUD {
  constructor(gameController) {
    this.game = gameController;
    this.merit = 0;
    this.incenseCount = 0;

    this.meritEl = document.getElementById('merit-count');
    this.incenseEl = document.getElementById('incense-count');
    this.wishInput = document.getElementById('wish-input');
    this.wishList = document.getElementById('wish-list');

    this.initEvents();
  }

  initEvents() {
    document.getElementById('btn-incense').addEventListener('click', () => {
      this.game.lightIncense();
      this.addMerit(10);
      this.incenseCount++;
      this.incenseEl.textContent = this.incenseCount;
      this.showNotification('🔥 Đã thắp 3 nén nhang - Phước đức +10');
    });

    document.getElementById('btn-pray').addEventListener('click', () => {
      this.game.pray();
      this.addMerit(25);
      this.showNotification('🙏 Nhất tâm bái Phật - Tâm hồn tịnh độ (+25 Phước Đức)');
    });

    document.getElementById('btn-bell').addEventListener('click', () => {
      this.game.ringBell();
      this.addMerit(5);
      this.showNotification('🔔 Tiếng chuông ngân vang, xua tan phiền muộn');
    });

    const audioBtn = document.getElementById('btn-audio');
    audioBtn.addEventListener('click', () => {
      const active = this.game.toggleAudio();
      audioBtn.textContent = active ? '🔊 Âm Thanh: Bật' : '🔇 Âm Thanh: Tắt';
      audioBtn.classList.toggle('audio-on', active);
    });

    document.getElementById('btn-submit-wish').addEventListener('click', () => {
      const text = this.wishInput.value.trim();
      if (!text) {
        alert('Vui lòng nhập lời nguyện cầu!');
        return;
      }
      this.addWishToFeed(text);
      this.addMerit(50);
      this.wishInput.value = '';
      this.showNotification('📜 Lời nguyện đã được gửi lên Tam Bảo (+50 Phước Đức)');
    });
  }

  addMerit(amount) {
    this.merit += amount;
    this.meritEl.textContent = this.merit;
  }

  addWishToFeed(text) {
    const li = document.createElement('li');
    li.innerHTML = `<span>🙏 ${this.escapeHtml(text)}</span>`;
    this.wishList.prepend(li);
  }

  showNotification(msg) {
    const div = document.createElement('div');
    div.className = 'floating-notification';
    div.textContent = msg;
    document.body.appendChild(div);
    setTimeout(() => div.remove(), 2000);
  }

  escapeHtml(str) {
    return str.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }
}
