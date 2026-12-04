import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import { useState } from 'react';
import { Activity, ArrowUpRight, CarFront, ChevronLeft, ChevronRight, Files, Gauge, LayoutDashboard, LogOut, Menu, MessageSquareText, Settings, ShieldCheck, GitCompareArrows } from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';

const nav = [
  { to: '/', label: 'Overview', icon: LayoutDashboard, end: true },
  { to: '/assistant', label: 'AI Assistant', icon: MessageSquareText },
  { to: '/documents', label: 'Brochure library', icon: Files },
  { to: '/compare', label: 'Compare vehicles', icon: GitCompareArrows },
  { to: '/settings', label: 'Settings', icon: Settings },
];
export default function AppLayout() {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const handleLogout = async () => { await logout(); navigate('/login'); };
  return <div className="app-shell">
    {mobileOpen && <button className="mobile-scrim" onClick={() => setMobileOpen(false)} aria-label="Close navigation" />}
    <aside className={`sidebar ${collapsed ? 'sidebar-collapsed' : ''} ${mobileOpen ? 'sidebar-mobile-open' : ''}`}>
      <div className="brand-lockup"><div className="brand-mark"><Gauge size={22} /></div>{!collapsed && <div><strong>INTELLIDRIVE</strong><span>HYUNDAI AUTOMOTIVE AI</span></div>}</div>
      {!collapsed && <div className="workspace-label">WORKSPACE</div>}
      <nav className="side-nav">{nav.map(({to,label,icon:Icon,end}) => <NavLink key={to} to={to} end={end} onClick={() => setMobileOpen(false)} className={({isActive}) => `nav-item ${isActive ? 'active' : ''}`} title={collapsed ? label : undefined}><Icon size={19}/>{!collapsed && <span>{label}</span>}{!collapsed && label === 'AI Assistant' && <span className="nav-pill">AI</span>}</NavLink>)}</nav>
      <div className="sidebar-spacer" />
      {!collapsed && <div className="sidebar-security"><ShieldCheck size={17}/><div><b>Private workspace</b><span>Your brochures stay yours.</span></div></div>}
      <button className="collapse-button" onClick={() => setCollapsed(!collapsed)}>{collapsed ? <ChevronRight size={17}/> : <ChevronLeft size={17}/>} {!collapsed && 'Collapse sidebar'}</button>
      <div className="sidebar-user"><div className="avatar">{(user?.display_name || user?.email || 'U').slice(0,1).toUpperCase()}</div>{!collapsed && <div className="user-meta"><b>{user?.display_name || 'Your workspace'}</b><span>{user?.email}</span></div>}<button className="icon-button subtle" onClick={handleLogout} title="Sign out"><LogOut size={17}/></button></div>
    </aside>
    <main className="main-area">
      <header className="topbar"><button className="icon-button mobile-menu" onClick={() => setMobileOpen(true)}><Menu size={20}/></button><div className="breadcrumb"><span>Workspace</span><ChevronRight size={14}/><b>Automotive intelligence</b></div><div className="topbar-right"><span className="live-dot"/> <span>Knowledge workspace</span><div className="topbar-avatar">{(user?.email || 'U').slice(0,1).toUpperCase()}</div></div></header>
      <div className="page-container"><Outlet /></div>
      <footer className="app-footer"><span>HYUNDAI INTELLIDRIVE</span><span>Answers grounded in your uploaded brochures <ArrowUpRight size={12}/></span></footer>
    </main>
  </div>;
}
