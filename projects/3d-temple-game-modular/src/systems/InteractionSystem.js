export class InteractionSystem {
  constructor(game) {
    this.game = game;
    this.promptEl = document.getElementById('interaction-prompt');
    this.currentAction = null;

    this.initInteractionKey();
  }

  initInteractionKey() {
    window.addEventListener('keydown', (e) => {
      if (e.key.toLowerCase() === 'e' && this.currentAction) {
        this.currentAction();
      }
    });
  }

  update(playerPos) {
    // 1. Check Incense Burner (0, 0, 3)
    const distToBurner = Math.hypot(playerPos.x, playerPos.z - 3);
    // 2. Check Altar (0, 0, -5)
    const distToAltar = Math.hypot(playerPos.x, playerPos.z - (-5));
    // 3. Check Meditation Spots
    const nearestSpot = this.game.templeScene.meditationSpots ? this.game.templeScene.meditationSpots.getNearestSpot(playerPos) : null;

    if (distToBurner < 2.2) {
      this.showPrompt('🔥 Nhấn [E] để Thắp Hương');
      this.currentAction = () => {
        this.game.lightIncense();
        this.game.hud.addMerit(10);
        this.game.hud.incenseCount++;
        this.game.hud.incenseEl.textContent = this.game.hud.incenseCount;
        this.game.hud.showNotification('🔥 Đã thắp hương thành công (+10 Phước Đức)');
      };
    } else if (distToAltar < 3.2) {
      this.showPrompt('🙏 Nhấn [E] để Lạy Phật & Cầu Nguyện');
      this.currentAction = () => {
        this.game.pray();
        this.game.hud.addMerit(25);
        this.game.hud.showNotification('🙏 Nhất tâm bái Phật (+25 Phước Đức)');
      };
    } else if (nearestSpot) {
      this.showPrompt('🧘 Nhấn [E] để Ngồi Thiền Tịnh Tâm');
      this.currentAction = () => {
        this.game.startMeditation(nearestSpot.position);
      };
    } else {
      this.hidePrompt();
      this.currentAction = null;
    }
  }

  showPrompt(text) {
    this.promptEl.textContent = text;
    this.promptEl.style.display = 'block';
  }

  hidePrompt() {
    this.promptEl.style.display = 'none';
  }
}
