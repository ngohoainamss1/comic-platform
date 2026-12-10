// [NEW] frontend/src/App.jsx
import React, { useEffect, useState, useRef } from 'react';
import Phaser from 'phaser';
import GameScene from './scenes/GameScene';
import { io } from 'socket.io-client';
import { Trophy, Zap, MessageSquare, Gift, Flame } from 'lucide-react';

const SOCKET_URL = 'http://localhost:3001';

export default function App() {
  const [roomId, setRoomId] = useState('room_1');
  const [tiktokUsername, setTiktokUsername] = useState('sample_streamer');
  const [connected, setConnected] = useState(false);
  const [position, setPosition] = useState(20000);
  const [maxDistance, setMaxDistance] = useState(40000);
  const [scores, setScores] = useState({ left: 0, right: 0 });
  const [chatFeed, setChatFeed] = useState([]);
  const [giftFeed, setGiftFeed] = useState([]);
  const gameRef = useRef(null);
  const socketRef = useRef(null);

  useEffect(() => {
    // Initialize Phaser Game
    const config = {
      type: Phaser.AUTO,
      width: window.innerWidth,
      height: window.innerHeight,
      parent: 'phaser-container',
      backgroundColor: '#00000000',
      scene: [GameScene]
    };

    gameRef.current = new Phaser.Game(config);

    // Initialize Socket.io
    const socket = io(SOCKET_URL);
    socketRef.current = socket;

    socket.on('connect', () => {
      console.info('Connected to backend socket');
      socket.emit('join_room', roomId);
    });

    socket.on('game_tick', (data) => {
      setPosition(data.position);
      setMaxDistance(data.maxDistance);
      window.dispatchEvent(new CustomEvent('game_tick_event', { detail: data }));
    });

    socket.on('chat_event', (data) => {
      setChatFeed((prev) => [data, ...prev.slice(0, 19)]);
    });

    socket.on('gift_event', (data) => {
      setGiftFeed((prev) => [data, ...prev.slice(0, 19)]);
      setScores((prev) => ({
        ...prev,
        [data.team]: data.newTeamScore
      }));
    });

    return () => {
      if (gameRef.current) {
        gameRef.current.destroy(true);
      }
      socket.disconnect();
    };
  }, []);

  const handleStartRoom = async () => {
    try {
      const res = await fetch(`${SOCKET_URL}/room/start`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ roomId, tiktokUsername })
      });
      const data = await res.json();
      console.info('Room started:', data);
      setConnected(true);
    } catch (err) {
      console.error('Failed to start room:', err);
    }
  };

  const progressPercentage = (position / maxDistance) * 100;

  return (
    <div className="relative w-screen h-screen overflow-hidden font-sans">
      {/* Phaser Canvas Container */}
      <div id="phaser-container" className="absolute inset-0 z-0" />

      {/* UI Overlay */}
      <div className="absolute inset-0 z-10 pointer-events-none flex flex-col justify-between p-4">
        {/* Top Bar */}
        <div className="pointer-events-auto bg-black/70 backdrop-blur-md border border-white/20 rounded-xl p-3 flex items-center justify-between shadow-2xl">
          <div className="flex items-center space-x-3">
            <Trophy className="text-yellow-400 w-6 h-6" />
            <span className="font-bold text-lg text-yellow-300">WIN: 8 / 20</span>
          </div>

          <div className="flex-1 mx-8">
            <div className="flex justify-between text-sm mb-1 font-semibold text-gray-300">
              <span>WATER TEAM (0m)</span>
              <span className="text-cyan-400">📍 Progress: {Math.round(position)} / {maxDistance}m</span>
              <span>STONE TITAN (40,000m)</span>
            </div>
            <div className="w-full bg-gray-700 h-4 rounded-full overflow-hidden p-0.5 border border-white/20">
              <div 
                className="bg-gradient-to-r from-blue-500 via-purple-500 to-red-500 h-full rounded-full transition-all duration-100"
                style={{ width: `${progressPercentage}%` }}
              />
            </div>
          </div>

          <div className="flex items-center space-x-3">
            {!connected ? (
              <div className="flex space-x-2">
                <input 
                  type="text" 
                  value={tiktokUsername} 
                  onChange={(e) => setTiktokUsername(e.target.value)} 
                  placeholder="TikTok Username"
                  className="px-3 py-1 bg-black/50 border border-white/30 rounded text-white text-sm"
                />
                <button 
                  onClick={handleStartRoom}
                  className="px-4 py-1 bg-gradient-to-r from-pink-500 to-red-500 text-white font-bold rounded shadow hover:opacity-90"
                >
                  Connect
                </button>
              </div>
            ) : (
              <span className="px-3 py-1 bg-green-600/80 text-white font-semibold rounded text-sm flex items-center gap-1">
                <Zap className="w-4 h-4" /> LIVE (@{tiktokUsername})
              </span>
            )}
          </div>
        </div>

        {/* Middle Area: Team HUDs & Chat/Gift Feeds */}
        <div className="flex-1 flex justify-between items-center my-4 pointer-events-none">
          {/* Left Team HUD */}
          <div className="pointer-events-auto bg-blue-950/80 backdrop-blur border border-blue-500/40 rounded-xl p-4 w-72 shadow-2xl">
            <h3 className="text-blue-400 font-extrabold text-lg flex items-center gap-2">
              <Flame className="w-5 h-5 text-blue-400" /> WATER TEAM
            </h3>
            <div className="mt-2 text-sm text-gray-200">
              <div>Score / Diamonds: <span className="font-bold text-blue-300">{scores.left}</span></div>
              <div>Active Frogs: <span className="font-bold text-green-300">42 Stacked</span></div>
            </div>
          </div>

          {/* Right Team HUD */}
          <div className="pointer-events-auto bg-red-950/80 backdrop-blur border border-red-500/40 rounded-xl p-4 w-72 shadow-2xl">
            <h3 className="text-red-400 font-extrabold text-lg flex items-center gap-2">
              <Flame className="w-5 h-5 text-red-400" /> STONE TITAN
            </h3>
            <div className="mt-2 text-sm text-gray-200">
              <div>Score / Diamonds: <span className="font-bold text-red-300">{scores.right}</span></div>
              <div>Active Boulders: <span className="font-bold text-orange-300">18 Active</span></div>
            </div>
          </div>
        </div>

        {/* Bottom Bar: Feeds & Leaderboards */}
        <div className="pointer-events-auto grid grid-cols-2 gap-4 h-40">
          {/* Gift Feed */}
          <div className="bg-black/70 backdrop-blur-md border border-white/20 rounded-xl p-3 overflow-y-auto flex flex-col shadow-2xl">
            <h4 className="text-xs font-bold text-yellow-400 uppercase tracking-wider mb-2 flex items-center gap-1">
              <Gift className="w-4 h-4" /> Live Gift Feed
            </h4>
            <div className="space-y-1 text-xs">
              {giftFeed.map((g, idx) => (
                <div key={idx} className="flex justify-between items-center bg-white/5 px-2 py-1 rounded">
                  <span className="font-semibold text-pink-400">{g.user}</span>
                  <span className="text-gray-300">sent {g.giftName} x{g.repeatCount || 1}</span>
                  <span className="text-yellow-300 font-bold">+{g.totalPoints} pts</span>
                </div>
              ))}
            </div>
          </div>

          {/* Chat Feed */}
          <div className="bg-black/70 backdrop-blur-md border border-white/20 rounded-xl p-3 overflow-y-auto flex flex-col shadow-2xl">
            <h4 className="text-xs font-bold text-cyan-400 uppercase tracking-wider mb-2 flex items-center gap-1">
              <MessageSquare className="w-4 h-4" /> TikTok Chat Overlay
            </h4>
            <div className="space-y-1 text-xs">
              {chatFeed.map((c, idx) => (
                <div key={idx} className="flex items-center space-x-2 bg-white/5 px-2 py-1 rounded">
                  <span className="font-semibold text-cyan-300">{c.user}:</span>
                  <span className="text-gray-200">{c.comment}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
