// [NEW] frontend/src/AdminDashboard.jsx
import React, { useState } from 'react';
import { Settings, Play, RefreshCw, Send, ShieldAlert } from 'lucide-react';

export default function AdminDashboard({ socket, roomId }) {
    const [username, setUsername] = useState('sample_streamer');
    const [testGift, setTestGift] = useState('Rose');
    const [diamondCount, setDiamondCount] = useState(1);
    const [team, setTeam] = useState('left');

    const handleStartRoom = async () => {
        try {
            const res = await fetch('http://localhost:3001/room/start', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ roomId, tiktokUsername: username })
            });
            const data = await res.json();
            alert(`Room started successfully: ${JSON.stringify(data)}`);
        } catch (err) {
            alert(`Error starting room: ${err.message}`);
        }
    };

    const handleSendTestGift = () => {
        if (socket) {
            socket.emit('test_gift', {
                roomId,
                user: 'TesterUser',
                giftName: testGift,
                diamondCount: Number(diamondCount),
                repeatCount: 1,
                team
            });
        }
    };

    return (
        <div className="bg-gray-900 border border-gray-700 rounded-2xl p-6 text-white w-96 shadow-2xl">
            <div className="flex items-center gap-2 border-b border-gray-700 pb-3 mb-4">
                <Settings className="w-6 h-6 text-yellow-400" />
                <h2 className="text-xl font-bold">Admin Control Panel</h2>
            </div>

            <div className="space-y-4 text-sm">
                <div>
                    <label className="block text-gray-400 mb-1">TikTok Streamer Username</label>
                    <div className="flex gap-2">
                        <input 
                            type="text" 
                            value={username} 
                            onChange={(e) => setUsername(e.target.value)}
                            className="flex-1 bg-gray-800 border border-gray-600 rounded px-3 py-2 text-white"
                        />
                        <button 
                            onClick={handleStartRoom}
                            className="bg-green-600 hover:bg-green-500 px-4 py-2 rounded font-bold flex items-center gap-1"
                        >
                            <Play className="w-4 h-4" /> Start
                        </button>
                    </div>
                </div>

                <hr className="border-gray-700" />

                <h3 className="font-semibold text-yellow-300 flex items-center gap-1">
                    <ShieldAlert className="w-4 h-4" /> Test Gift Simulator
                </h3>

                <div>
                    <label className="block text-gray-400 mb-1">Target Team</label>
                    <select 
                        value={team} 
                        onChange={(e) => setTeam(e.target.value)}
                        className="w-full bg-gray-800 border border-gray-600 rounded px-3 py-2 text-white"
                    >
                        <option value="left">Left Team (Water / Train)</option>
                        <option value="right">Right Team (Stone Titan)</option>
                    </select>
                </div>

                <div>
                    <label className="block text-gray-400 mb-1">Gift Name & Diamonds</label>
                    <div className="grid grid-cols-2 gap-2">
                        <select 
                            value={testGift} 
                            onChange={(e) => setTestGift(e.target.value)}
                            className="bg-gray-800 border border-gray-600 rounded px-3 py-2 text-white"
                        >
                            <option value="Rose">Rose (1 D)</option>
                            <option value="Ice Cream">Ice Cream (10 D)</option>
                            <option value="Rocket">Rocket (100 D)</option>
                            <option value="Universe">Universe (30,000 D)</option>
                        </select>
                        <input 
                            type="number" 
                            value={diamondCount} 
                            onChange={(e) => setDiamondCount(e.target.value)}
                            className="bg-gray-800 border border-gray-600 rounded px-3 py-2 text-white"
                        />
                    </div>
                </div>

                <button 
                    onClick={handleSendTestGift}
                    className="w-full bg-gradient-to-r from-pink-500 to-purple-600 hover:opacity-90 py-2.5 rounded font-bold flex items-center justify-center gap-2 shadow-lg"
                >
                    <Send className="w-4 h-4" /> Send Simulation Gift
                </button>
            </div>
        </div>
    );
}
