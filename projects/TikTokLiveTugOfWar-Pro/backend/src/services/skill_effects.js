// [NEW] backend/src/services/skill_effects.js

class SkillEffectManager {
    constructor(io) {
        this.io = io;
    }

    triggerSkill(roomId, giftName, diamondCount, team, user) {
        let skillName = null;
        let forceBonus = 0;
        let duration = 0;

        if (diamondCount >= 30000) {
            skillName = team === 'left' ? 'THỦY TRIỀU ĐẠI HỒNG THỦY! 🌊' : 'ĐỊA CHẤN SƠN TINH! ⛰️';
            forceBonus = 500000;
            duration = 5000; // 5 seconds mega boost
        } else if (diamondCount >= 1000) {
            skillName = 'TÀU HỎA BỨT PHÁ SIÙ TỐC! 🚂🔥';
            forceBonus = 25000;
            duration = 3000;
        } else if (diamondCount >= 100) {
            skillName = 'TÊN LỬA CÔNG PHÁ! 🚀';
            forceBonus = 1500;
            duration = 1000;
        }

        if (skillName) {
            this.io.to(roomId).emit('special_skill_trigger', {
                user,
                team,
                giftName,
                diamondCount,
                skillName,
                forceBonus,
                duration
            });
            console.info(`[SKILL TRIGGERED] Room ${roomId} | Team ${team} | ${skillName} by @${user} (${diamondCount} diamonds)`);
        }

        return forceBonus;
    }
}

module.exports = SkillEffectManager;
