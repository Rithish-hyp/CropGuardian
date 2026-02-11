import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { Shield, ShieldAlert, Video, VideoOff, Zap, Activity, Info, Bell, Plus, MoreHorizontal } from 'lucide-react';
import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from 'recharts';
import { db } from '../firebase';
import { ref, onValue } from 'firebase/database';

// Use current hostname (works for localhost and LAN IP)
const API_URL = `http://${window.location.hostname}:8000/api`;

const Dashboard = () => {
    const [cameraActive, setCameraActive] = useState(false);
    const [status, setStatus] = useState(null);
    const [history, setHistory] = useState([]);
    const [iotData, setIotData] = useState(null);

    // Compute Weekly Intrusions (last 7 days) from real history data
    const weeklyData = React.useMemo(() => {
        const days = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
        const counts = { Sun: 0, Mon: 0, Tue: 0, Wed: 0, Thu: 0, Fri: 0, Sat: 0 };

        const now = new Date();
        const sevenDaysAgo = new Date(now.getTime() - 7 * 24 * 60 * 60 * 1000);

        if (Array.isArray(history)) {
            history.forEach(event => {
                if (event.timestamp) {
                    const eventDate = new Date(event.timestamp);
                    if (eventDate >= sevenDaysAgo) {
                        const dayName = days[eventDate.getDay()];
                        counts[dayName]++;
                    }
                }
            });
        }

        // Return in order starting from today going back
        const todayIndex = now.getDay();
        const orderedDays = [];
        for (let i = 6; i >= 0; i--) {
            const dayIndex = (todayIndex - i + 7) % 7;
            orderedDays.push({ name: days[dayIndex], val: counts[days[dayIndex]] });
        }
        return orderedDays;
    }, [history]);

    // Compute Intrusion Trends (last 14 days) from real history data
    const trendData = React.useMemo(() => {
        const data = [];
        const now = new Date();

        for (let i = 13; i >= 0; i--) {
            const date = new Date(now.getTime() - i * 24 * 60 * 60 * 1000);
            const dayOfMonth = date.getDate();
            const dateStr = date.toISOString().split('T')[0]; // YYYY-MM-DD

            let count = 0;
            if (Array.isArray(history)) {
                history.forEach(event => {
                    if (event.timestamp) {
                        const eventDateStr = event.timestamp.split('T')[0];
                        if (eventDateStr === dateStr) {
                            count++;
                        }
                    }
                });
            }

            data.push({ d: dayOfMonth, v: count });
        }
        return data;
    }, [history]);

    useEffect(() => {
        // 1. Fetch Local Backend Status (Polling)
        const interval = setInterval(() => fetchStatus(), 1000);

        // 2. Listen to Firebase Realtime Database (WebSocket)
        const iotRef = ref(db, 'iot');
        const unsubscribe = onValue(iotRef, (snapshot) => {
            const data = snapshot.val();
            setIotData(data);
        });

        return () => {
            clearInterval(interval);
            unsubscribe();
        };
    }, []);

    const fetchStatus = async () => {
        try {
            const res = await axios.get(`${API_URL}/status`);
            setStatus(res.data);

            // Also fetch history
            const histRes = await axios.get(`${API_URL}/history`);
            // Reverse so newest is first
            const historyData = Array.isArray(histRes.data) ? histRes.data.reverse() : [];
            setHistory(historyData);
        } catch (err) { console.error(err); }
    };

    const toggleCamera = async () => {
        try {
            if (cameraActive) await axios.post(`${API_URL}/camera/stop`);
            else await axios.post(`${API_URL}/camera/start`);
            setCameraActive(!cameraActive);
        } catch (err) { console.error(err); }
    };

    const isSafe = status?.detection_status?.is_safe !== false;

    return (
        <div className="p-8 max-w-[1600px] mx-auto min-h-screen">
            {/* Header */}
            <header className="flex justify-between items-center mb-8">
                <div className="flex items-center gap-3">
                    <div className="bg-green-100 p-2 rounded-lg">
                        <Shield className="text-green-600" size={24} />
                    </div>
                    <div>
                        <h1 className="text-xl font-bold text-slate-800">CropGuardian</h1>
                        <p className="text-xs text-slate-500">Eco-Friendly Farm Protection System</p>
                    </div>
                </div>
                <button className="p-2 bg-white border border-slate-200 rounded-lg shadow-sm hover:bg-slate-50 text-slate-600">
                    <MoreHorizontal size={20} />
                </button>
            </header>

            <div className="grid grid-cols-12 gap-6">

                {/* --- Left Column: Status & Camera --- */}
                <div className="col-span-12 lg:col-span-8 space-y-6">

                    {/* Top Status Cards Row */}
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                        {/* Main Status Circle */}
                        <div className="bg-white rounded-2xl p-6 shadow-card border border-slate-100 flex flex-col items-center justify-center text-center">
                            <div className={`w-24 h-24 rounded-full flex items-center justify-center mb-4 transition-all ${isSafe ? 'bg-green-50' : 'bg-red-50 animate-pulse'}`}>
                                <div className={`w-16 h-16 rounded-full flex items-center justify-center ${isSafe ? 'bg-green-500 shadow-lg shadow-green-200' : 'bg-red-500 shadow-lg shadow-red-200'}`}>
                                    {isSafe ? <Shield size={32} className="text-white" /> : <ShieldAlert size={32} className="text-white" />}
                                </div>
                            </div>
                            <h2 className={`text-2xl font-bold ${isSafe ? 'text-green-600' : 'text-red-600'}`}>
                                {isSafe ? 'ALL CLEAR' : 'INTRUDER'}
                            </h2>
                            <p className="text-slate-400 text-sm">Live Field Status</p>
                        </div>

                        {/* Middle Info Column */}
                        <div className="space-y-6">
                            <div className="bg-white rounded-2xl p-5 shadow-card border border-slate-100 relative overflow-hidden">
                                <div className="flex justify-between items-start mb-2">
                                    <span className="text-xs font-semibold text-slate-400 uppercase">Defense System</span>
                                    <Shield size={16} className="text-slate-300" />
                                </div>
                                <h3 className={`text-xl font-bold ${isSafe ? 'text-slate-800' : 'text-red-600 animate-pulse'}`}>
                                    {/* Prioritize Firebase 'buzzer' state if available */}
                                    {iotData?.buzzer === "ON" || !isSafe ? 'ACTIVATED' : 'Monitoring'}
                                </h3>
                                <div className={`absolute bottom-0 left-0 h-1 ${isSafe && iotData?.buzzer !== "ON" ? 'bg-green-500' : 'bg-red-500'} w-full`}></div>
                            </div>
                            <div className="bg-white rounded-2xl p-5 shadow-card border border-slate-100">
                                <div className="flex justify-between items-start mb-2">
                                    <span className="text-xs font-semibold text-slate-400 uppercase">Detection Distance</span>
                                    <Info size={16} className="text-slate-300" />
                                </div>
                                <h3 className="text-xl font-bold text-slate-800">
                                    {/* Show exact distance from Firebase if available */}
                                    {iotData?.distance_cm !== undefined ? `${iotData.distance_cm} cm` : (status?.detection_status?.is_safe === false ? 'Distance: Close' : '--')}
                                </h3>
                            </div>
                        </div>

                        {/* Right Info Column */}
                        <div className="space-y-6">
                            <div className="bg-white rounded-2xl p-5 shadow-card border border-slate-100">
                                <div className="flex justify-between items-start mb-2">
                                    <span className="text-xs font-semibold text-slate-400 uppercase">Deterrent Status</span>
                                    <Zap size={16} className="text-slate-300" />
                                </div>
                                <h3 className="text-xl font-bold text-slate-800">
                                    {/* Show Servo status from Firebase */}
                                    {iotData?.servo === "ON" || status?.detection_status?.action_taken ? 'ACTIVE' : 'IDLE'}
                                </h3>
                                {(iotData?.servo === "ON" || status?.detection_status?.action_taken) && (
                                    <p className="text-xs text-green-600 font-medium mt-1">Servo: {iotData?.servo || 'Auto'}</p>
                                )}
                            </div>
                            <div className="bg-white rounded-2xl p-5 shadow-card border border-slate-100">
                                <div className="flex justify-between items-start mb-2">
                                    <span className="text-xs font-semibold text-slate-400 uppercase">Last Intrusion</span>
                                    <Activity size={16} className="text-slate-300" />
                                </div>
                                <h3 className="text-xl font-bold text-slate-800">
                                    {status?.detection_status?.detected_object || 'None'}
                                </h3>
                            </div>
                        </div>
                    </div>

                    {/* Camera Feed Section (Replaces Species Identifier) */}
                    <div className="bg-white rounded-2xl p-6 shadow-card border border-slate-100 h-[500px] flex flex-col">
                        <div className="flex justify-between items-center mb-6">
                            <div>
                                <h3 className="text-lg font-bold text-slate-800 flex items-center gap-2">
                                    <Video size={20} className="text-primary" /> Live Surveillance
                                </h3>
                                <p className="text-xs text-slate-400 mt-1">Real-time object detection feed (Replaces Image Upload)</p>
                            </div>
                            {cameraActive && (
                                <span className="flex items-center gap-2 px-3 py-1 bg-red-50 text-red-600 rounded-full text-xs font-bold animate-pulse">
                                    <span className="w-2 h-2 rounded-full bg-red-600"></span> LIVE
                                </span>
                            )}
                        </div>

                        <div className="flex-1 bg-slate-50 rounded-xl border border-slate-100 border-dashed overflow-hidden relative flex items-center justify-center group">
                            {cameraActive ? (
                                <img
                                    src={`${API_URL}/video_feed`}
                                    className="w-full h-full object-contain"
                                    alt="Live Feed"
                                    onError={(e) => {
                                        console.error('Camera feed error');
                                        // Don't hide on error, keep showing
                                    }}
                                />
                            ) : (
                                <div className="text-center">
                                    <div className="w-16 h-16 bg-white rounded-full flex items-center justify-center shadow-sm mx-auto mb-4 group-hover:scale-110 transition-transform cursor-pointer" onClick={toggleCamera}>
                                        <Video size={32} className="text-primary" />
                                    </div>
                                    <p className="text-slate-500 font-medium">Click to Activate Camera</p>
                                    <p className="text-xs text-slate-400 mt-1">System is currently offline</p>
                                </div>
                            )}

                            {/* Hover Overlay to Stop */}
                            {cameraActive && (
                                <div className="absolute inset-0 bg-black/50 opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center">
                                    <button
                                        onClick={toggleCamera}
                                        className="bg-white/90 text-red-600 px-6 py-3 rounded-full font-bold shadow-lg hover:bg-white flex items-center gap-2"
                                    >
                                        <VideoOff size={20} /> Stop Feed
                                    </button>
                                </div>
                            )}
                        </div>

                        <div className="mt-4 bg-slate-50 p-4 rounded-xl border border-slate-100 flex items-center justify-center text-slate-400 text-sm">
                            <Info size={16} className="mr-2" />
                            Awaiting triggers for analysis...
                        </div>
                    </div>

                    {/* Recent Activity Log */}
                    <div className="bg-white rounded-2xl p-6 shadow-card border border-slate-100">
                        <h3 className="text-lg font-bold text-slate-800 mb-4 flex items-center gap-2">
                            <Activity size={20} className="text-slate-400" /> Recent Activity
                        </h3>
                        <div className="space-y-0 max-h-[300px] overflow-y-auto custom-scrollbar">
                            {!Array.isArray(history) || history.length === 0 ? (
                                <p className="text-slate-400 text-sm text-center py-4">No recent activity</p>
                            ) : (
                                history.slice(0, 5).map((event, idx) => (
                                    <div key={idx} className="flex gap-4 py-3 border-b border-slate-50 text-sm hover:bg-slate-50 px-2 rounded-lg transition-colors items-center">
                                        {/* Screenshot Thumbnail */}
                                        {event.image_path ? (
                                            <img
                                                src={`http://localhost:8000${event.image_path}`}
                                                className="w-16 h-12 rounded object-cover border border-slate-200"
                                                alt="Capture"
                                            />
                                        ) : (
                                            <div className="w-16 h-12 bg-slate-100 rounded flex items-center justify-center text-slate-300"><VideoOff size={16} /></div>
                                        )}

                                        <div className="flex-1">
                                            <span className="font-semibold text-slate-700 block text-base">{event.alert_msg || event.detected_object || 'Unknown Event'}</span>
                                            <span className="text-slate-400 text-xs">
                                                {event.timestamp ? new Date(event.timestamp).toLocaleString() : '--'}
                                            </span>
                                        </div>

                                        <div className="text-right">
                                            <span className={`font-medium px-2 py-1 rounded text-xs ${event.detected_object === 'monkey' ? 'bg-orange-100 text-orange-600' : 'bg-red-100 text-red-600'}`}>
                                                {event.action_taken || 'Detected'}
                                            </span>
                                        </div>
                                    </div>
                                ))
                            )}
                        </div>
                    </div>

                </div>

                {/* --- Right Column: Graphs --- */}
                <div className="col-span-12 lg:col-span-4 space-y-6">

                    {/* Weekly Intrusions */}
                    <div className="bg-white rounded-2xl p-6 shadow-card border border-slate-100">
                        <div className="mb-6">
                            <h3 className="text-lg font-bold text-slate-800 flex items-center gap-2">
                                <Activity size={20} className="text-primary" /> Weekly Intrusions
                            </h3>
                            <p className="text-xs text-slate-400">Intrusions over the last 7 days</p>
                        </div>
                        <div className="h-[200px]">
                            <ResponsiveContainer width="100%" height={200} minWidth={100} minHeight={100}>
                                <AreaChart data={weeklyData}>
                                    <defs>
                                        <linearGradient id="colorVal" x1="0" y1="0" x2="0" y2="1">
                                            <stop offset="5%" stopColor="#10b981" stopOpacity={0.1} />
                                            <stop offset="95%" stopColor="#10b981" stopOpacity={0} />
                                        </linearGradient>
                                    </defs>
                                    <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f1f5f9" />
                                    <XAxis dataKey="name" axisLine={false} tickLine={false} tick={{ fill: '#94a3b8', fontSize: 12 }} dy={10} />
                                    <YAxis axisLine={false} tickLine={false} tick={{ fill: '#94a3b8', fontSize: 12 }} />
                                    <Tooltip contentStyle={{ borderRadius: '8px', border: 'none', boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)' }} />
                                    <Area type="monotone" dataKey="val" stroke="#10b981" strokeWidth={2} fillOpacity={1} fill="url(#colorVal)" />
                                </AreaChart>
                            </ResponsiveContainer>
                        </div>
                    </div>

                    {/* Intrusion Trends */}
                    <div className="bg-white rounded-2xl p-6 shadow-card border border-slate-100">
                        <div className="mb-6">
                            <h3 className="text-lg font-bold text-slate-800 flex items-center gap-2">
                                <Activity size={20} className="text-yellow-500" /> Intrusion Trends
                            </h3>
                            <p className="text-xs text-slate-400">Overview of events over last 14 days</p>
                        </div>
                        <div className="h-[200px]">
                            <ResponsiveContainer width="100%" height={200} minWidth={100} minHeight={100}>
                                <AreaChart data={trendData}>
                                    <defs>
                                        <linearGradient id="colorTrend" x1="0" y1="0" x2="0" y2="1">
                                            <stop offset="5%" stopColor="#eab308" stopOpacity={0.1} />
                                            <stop offset="95%" stopColor="#eab308" stopOpacity={0} />
                                        </linearGradient>
                                    </defs>
                                    <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f1f5f9" />
                                    <Tooltip contentStyle={{ borderRadius: '8px', border: 'none', boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)' }} />
                                    <Area type="monotone" dataKey="v" stroke="#eab308" strokeWidth={2} fillOpacity={1} fill="url(#colorTrend)" />
                                </AreaChart>
                            </ResponsiveContainer>
                        </div>
                    </div>

                </div>
            </div>
        </div>
    );
};

export default Dashboard;
