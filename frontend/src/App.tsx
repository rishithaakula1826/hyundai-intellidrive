import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider } from './contexts/AuthContext';
import ProtectedRoute from './components/ProtectedRoute';
import AppLayout from './layouts/AppLayout';
import AuthPage from './pages/AuthPage';
import DashboardPage from './pages/DashboardPage';
import DocumentsPage from './pages/DocumentsPage';
import ChatPage from './pages/ChatPage';
import ComparePage from './pages/ComparePage';
import SettingsPage from './pages/SettingsPage';
import './styles.css';

export default function App() {
  return <BrowserRouter><AuthProvider><Routes>
    <Route path="/login" element={<AuthPage mode="login"/>}/><Route path="/register" element={<AuthPage mode="register"/>}/>
    <Route element={<ProtectedRoute/>}><Route element={<AppLayout/>}>
      <Route path="/" element={<DashboardPage/>}/><Route path="/documents" element={<DocumentsPage/>}/><Route path="/assistant" element={<ChatPage/>}/><Route path="/compare" element={<ComparePage/>}/><Route path="/settings" element={<SettingsPage/>}/>
    </Route></Route><Route path="*" element={<Navigate to="/" replace/>}/>
  </Routes></AuthProvider></BrowserRouter>;
}
