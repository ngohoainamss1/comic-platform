export class OracleModal {
  constructor(game) {
    this.game = game;
    this.buildModalDOM();
  }

  buildModalDOM() {
    this.overlay = document.createElement('div');
    this.overlay.className = 'modal-overlay';
    this.overlay.style.display = 'none';

    this.overlay.innerHTML = `
      <div class="modal-card oracle-card">
        <h2>🔮 Xin Xăm & Gieo Quẻ Trụ Trì AI 🪷</h2>
        <p>Thành tâm khấn nguyện, Trụ Trì AI sẽ soi sáng tâm thức và ban thẻ linh ứng cho bạn.</p>
        
        <div class="form-group">
          <label>Điều Cầu Nguyện / Trăn Trở:</label>
          <input type="text" id="oracle-query-input" placeholder="Ví dụ: Công việc, sự nghiệp, bình an gia đạo..." maxlength="80" />
        </div>

        <div id="oracle-result-box" style="display:none; margin: 16px 0; padding: 16px; background: rgba(30, 41, 59, 0.9); border-radius: 12px; border: 1px solid #fbbf24; text-align: left;">
          <h4 id="oracle-fortune" style="color: #fbbf24; margin-bottom: 6px; font-size: 1.1rem;">🪷 Đại Cát</h4>
          <p id="oracle-quote" style="font-style: italic; color: #e2e8f0; margin-bottom: 8px; font-size: 0.95rem;"></p>
          <p id="oracle-advice" style="color: #94a3b8; font-size: 0.85rem;"></p>
        </div>

        <div style="display: flex; gap: 12px;">
          <button id="btn-draw-oracle" class="zen-btn primary" style="flex: 1;">Quẻ Linh Ứng</button>
          <button id="btn-close-oracle" class="zen-btn" style="background: #475569; flex: 1;">Đóng</button>
        </div>
      </div>
    `;

    document.body.appendChild(this.overlay);

    document.getElementById('btn-close-oracle').addEventListener('click', () => {
      this.hide();
    });

    document.getElementById('btn-draw-oracle').addEventListener('click', () => {
      this.drawOracle();
    });
  }

  show() {
    this.overlay.style.display = 'flex';
    document.getElementById('oracle-result-box').style.display = 'none';
    document.getElementById('oracle-query-input').value = '';
  }

  hide() {
    this.overlay.style.display = 'none';
  }

  drawOracle() {
    const query = document.getElementById('oracle-query-input').value.trim() || 'Bình an cát tường';
    this.game.audioSystem.playGong();

    // AI Wisdom database (Breakthrough feature simulation)
    const wisdoms = [
      {
        fortune: "🌟 ĐẠI CÁT - VẠN SỰ NHƯ Ý",
        quote: "Tâm tịnh thì hoa nở, vạn vật tự khắc hanh thông.",
        advice: "Mọi nỗ lực của bạn sắp đơm hoa kết trái. Hãy giữ vững tâm nguyện và tiếp tục hành thiện phước."
      },
      {
        fortune: "🌿 TRUNG CÁT - AN KHANG THỊNH VƯỢNG",
        quote: "Nước chảy đá mòn, kiên trì ắt thành tựu.",
        advice: "Đừng vội nản lòng trước thử thách. Sự kiên định của bạn đang tạo nên nền móng vững chắc cho tương lai."
      },
      {
        fortune: "✨ CÁT TƯỜNG - TÂM AN TRÍ SÁNG",
        quote: "Buông xả phiền muộn, tự khắc thênh thang.",
        advice: "Hãy gác lại những lo toan không cần thiết. Trí tuệ sáng suốt xuất hiện khi tâm hồn không còn vướng bận."
      }
    ];

    const selected = wisdoms[Math.floor(Math.random() * wisdoms.length)];

    document.getElementById('oracle-fortune').textContent = selected.fortune;
    document.getElementById('oracle-quote').textContent = `"${selected.quote}"`;
    document.getElementById('oracle-advice').textContent = selected.advice;
    document.getElementById('oracle-result-box').style.display = 'block';

    this.game.hud.addMerit(100);
    this.game.hud.showNotification('🔮 Xin xăm thành công (+100 Phước Đức từ Trụ Trì AI)');
  }
}
