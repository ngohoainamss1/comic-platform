const express = require('express');
const http = require('http');
const { Server } = require('socket.io');
const sqlite3 = require('sqlite3').verbose();
const cors = require('cors');
const path = require('path');

const app = express();
const server = http.createServer(app);
const io = new Server(server);

app.use(cors());
app.use(express.json());
app.use(express.static(path.join(__dirname, 'public')));

// Database setup
const dbPath = path.join(__dirname, 'facebook.db');
const db = new sqlite3.Database(dbPath, (err) => {
  if (err) console.error('Database connection error:', err.message);
  else console.log('Connected to SQLite database.');
});

// Initialize Tables
db.serialize(() => {
  db.run(`CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    avatar TEXT NOT NULL
  )`);

  db.run(`CREATE TABLE IF NOT EXISTS posts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    content TEXT NOT NULL,
    image TEXT,
    likes INTEGER DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(user_id) REFERENCES users(id)
  )`);

  db.run(`CREATE TABLE IF NOT EXISTS comments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id INTEGER,
    user_id INTEGER,
    content TEXT NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(post_id) REFERENCES posts(id),
    FOREIGN KEY(user_id) REFERENCES users(id)
  )`);

  // Seed default user if empty
  db.get(`SELECT COUNT(*) as count FROM users`, (err, row) => {
    if (row.count === 0) {
      db.run(`INSERT INTO users (name, avatar) VALUES ('Phật Tử An Lạc', 'https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=100')`);
      db.run(`INSERT INTO users (name, avatar) VALUES ('Cognitive Mesh AI', 'https://images.unsplash.com/photo-1535713875002-d1d0cf377fde?w=100')`);
    }
  });
});

// REST API Routes
app.get('/api/posts', (req, res) => {
  const query = `
    SELECT posts.*, users.name as user_name, users.avatar as user_avatar 
    FROM posts 
    JOIN users ON posts.user_id = users.id 
    ORDER BY posts.created_at DESC
  `;
  db.all(query, [], (err, rows) => {
    if (err) return res.status(500).json({ error: err.message });
    res.json(rows);
  });
});

app.post('/api/posts', (req, res) => {
  const { user_id, content, image } = req.body;
  const query = `INSERT INTO posts (user_id, content, image) VALUES (?, ?, ?)`;
  db.run(query, [user_id || 1, content, image || ''], function(err) {
    if (err) return res.status(500).json({ error: err.message });
    
    db.get(`SELECT posts.*, users.name as user_name, users.avatar as user_avatar FROM posts JOIN users ON posts.user_id = users.id WHERE posts.id = ?`, [this.lastID], (err, row) => {
      if (row) {
        io.emit('new_post', row); // Real-time broadcast via Socket.io
        res.json(row);
      }
    });
  });
});

app.post('/api/posts/:id/like', (req, res) => {
  const postId = req.params.id;
  db.run(`UPDATE posts SET likes = likes + 1 WHERE id = ?`, [postId], function(err) {
    if (err) return res.status(500).json({ error: err.message });
    io.emit('update_like', { postId });
    res.json({ success: true });
  });
});

// Socket.io connection
io.on('connection', (socket) => {
  console.log('A user connected via WebSocket.');
  socket.on('disconnect', () => console.log('User disconnected.'));
});

const PORT = process.env.PORT || 3000;
server.listen(PORT, () => {
  console.log(`🚀 Facebook Fullstack Clone Server running at http://localhost:${PORT}`);
});
