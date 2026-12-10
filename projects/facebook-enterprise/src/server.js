const express = require('express');
const http = require('http');
const { Server } = require('socket.io');
const cors = require('cors');
const path = require('path');
const FeedService = require('./services/feedService');
const db = require('./database/db');

const app = express();
const server = http.createServer(app);
const io = new Server(server);

app.use(cors());
app.use(express.json());
app.use(express.static(path.join(__dirname, '../public')));

// REST API Endpoints
app.get('/api/v1/posts', (req, res) => {
  const limit = parseInt(req.query.limit) || 20;
  const offset = parseInt(req.query.offset) || 0;
  
  FeedService.getFeed(limit, offset, (err, rows) => {
    if (err) return res.status(500).json({ success: false, error: err.message });
    res.json({ success: true, data: rows });
  });
});

app.post('/api/v1/posts', (req, res) => {
  const { user_id, content, image } = req.body;
  if (!content) return res.status(400).json({ success: false, error: 'Content is required' });

  FeedService.createPost(user_id || 1, content, image, (err, row) => {
    if (err) return res.status(500).json({ success: false, error: err.message });
    
    // Broadcast via WebSocket
    io.emit('event:new_post', row);
    res.json({ success: true, data: row });
  });
});

app.post('/api/v1/posts/:id/like', (req, res) => {
  const postId = req.params.id;
  FeedService.likePost(postId, (err, row) => {
    if (err) return res.status(500).json({ success: false, error: err.message });
    
    io.emit('event:update_like', { postId, likes: row.likes });
    res.json({ success: true, data: row });
  });
});

// WebSocket connection
io.on('connection', (socket) => {
  console.log(`[WebSocket] Client connected: ${socket.id}`);
  socket.on('disconnect', () => {
    console.log(`[WebSocket] Client disconnected: ${socket.id}`);
  });
});

const PORT = process.env.PORT || 4000;
server.listen(PORT, () => {
  console.log(`🌟 [Facebook Enterprise] Server running at http://localhost:${PORT}`);
});
