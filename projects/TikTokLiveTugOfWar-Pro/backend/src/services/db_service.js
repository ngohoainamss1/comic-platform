// [NEW] backend/src/services/db_service.js
const { PrismaClient } = require('@prisma/client');
const prisma = new PrismaClient();

class DatabaseService {
    static async recordGiftTransaction({ tiktokUniqueId, nickname, avatarUrl, matchId, giftName, diamondCount, repeatCount, team }) {
        try {
            const totalPoints = diamondCount * repeatCount;

            // Upsert user
            let user = await prisma.user.findUnique({ where: { tiktokUniqueId } });
            if (!user) {
                user = await prisma.user.create({
                    data: {
                        tiktokUniqueId,
                        nickname,
                        avatarUrl,
                        totalDiamonds: totalPoints
                    }
                });
            } else {
                user = await prisma.user.update({
                    where: { tiktokUniqueId },
                    data: { totalDiamonds: { increment: totalPoints }, nickname, avatarUrl }
                });
            }

            // Record transaction
            const transaction = await prisma.giftTransaction.create({
                data: {
                    matchId,
                    userId: user.id,
                    giftName,
                    diamondCount,
                    repeatCount,
                    totalPoints,
                    team
                }
            });

            return { user, transaction };
        } catch (error) {
            console.error('Failed to record gift transaction in DB:', error);
            return null;
        }
    }

    static async getLeaderboard(limit = 10) {
        try {
            return await prisma.user.findMany({
                orderBy: { totalDiamonds: 'desc' },
                take: limit
            });
        } catch (error) {
            console.error('Failed to fetch leaderboard:', error);
            return [];
        }
    }
}

module.exports = DatabaseService;
