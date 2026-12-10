const db = require('../database/db');

class FeedService {
  static getFeed(limit = 20, offset = 0, callback) {
    const query = `
      SELECT posts.*, users.name as user_name, users.avatar as user_avatar 
      FROM posts 
      JOIN users ON posts.user_id = users.id 
      ORDER BY posts.created_at DESC 
      LIMIT ? OFFSET ?
    `;
    db.all(query, [limit, offset], callback);
  }

  static createPost(userId, content, image, callback) {
    const query = `INSERT INTO posts (user_id, content, image) VALUES (?, ?, ?)`;
    db.run(query, [userId, content, image || ''], function(err) {
      if (err) return callback(err);
      
      const postId = this.lastID;
      db.get(`
        SELECT posts.*, users.name as user_name, users.avatar as user_avatar 
        FROM posts 
        JOIN users ON posts.user_id = users.id 
        WHERE posts.id = ?
      `, [postId], callback);
    });
  }

  static likePost(postId, callback) {
    db.run(`UPDATE posts SET likes = likes + 1 WHERE id = ?`, [postId], function(err) {
      if (err) return callback(err);
      db.get(`SELECT likes FROM posts WHERE id = ?`, [postId], callback);
    });
  }
}

module.exports = FeedService;
