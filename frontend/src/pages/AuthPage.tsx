import { FormEvent, useState } from 'react';
import { ArrowRight, Eye, EyeOff, Gauge, ShieldCheck, Sparkles } from 'lucide-react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { errorMessage } from '../services/api';

export default function AuthPage({ mode }: { mode: 'login'|'register' }) {
  const isLogin = mode === 'login';
  const [email, setEmail] = useState(''); const [password, setPassword] = useState(''); const [show, setShow] = useState(false); const [busy, setBusy] = useState(false); const [error, setError] = useState('');
  const { login, register } = useAuth(); const navigate = useNavigate(); const location = useLocation();
  const submit = async (event: FormEvent) => { event.preventDefault(); setError(''); setBusy(true); try { if (isLogin) await login(email, password); else await register(email, password); navigate((location.state as {from?:{pathname:string}})?.from?.pathname || '/', {replace:true}); } catch (err) { setError(errorMessage(err)); } finally { setBusy(false); } };
  return <div className="auth-screen">
    <section className="auth-visual"><div className="auth-visual-top"><div className="brand-mark"><Gauge size={23}/></div><span>HYUNDAI <b>INTELLIDRIVE</b></span></div><div className="auth-visual-content"><div className="eyebrow light"><Sparkles size={14}/> AUTOMOTIVE INTELLIGENCE</div><h1>Clarity for every<br/><em>car decision.</em></h1><p>Your brochure-grounded automotive consultant. Explore features, compare variants and make informed decisions with confidence.</p><div className="auth-feature-list"><div><ShieldCheck size={18}/><span>Private document workspace</span></div><div><Gauge size={18}/><span>Evidence-led vehicle insights</span></div></div></div><div className="auth-visual-foot">A smarter way to understand every detail.</div></section>
    <section className="auth-form-panel"><div className="auth-form-wrap"><div className="mobile-auth-brand"><div className="brand-mark"><Gauge size={20}/></div><b>HYUNDAI INTELLIDRIVE</b></div><div className="auth-kicker">YOUR AUTOMOTIVE WORKSPACE</div><h2>{isLogin ? 'Welcome back' : 'Create your account'}</h2><p className="auth-subtitle">{isLogin ? 'Sign in to continue exploring your vehicle knowledge base.' : 'Set up a secure workspace for your Hyundai brochures.'}</p>
      <form onSubmit={submit} className="auth-form"><label>Email address</label><input type="email" autoComplete="email" placeholder="you@example.com" value={email} onChange={e=>setEmail(e.target.value)} required/><label>Password</label><div className="password-wrap"><input type={show?'text':'password'} autoComplete={isLogin?'current-password':'new-password'} placeholder={isLogin?'Enter your password':'At least 10 characters'} value={password} onChange={e=>setPassword(e.target.value)} minLength={isLogin?1:10} required/><button type="button" onClick={()=>setShow(!show)} aria-label="Toggle password visibility">{show?<EyeOff size={17}/>:<Eye size={17}/>}</button></div>{error && <div className="form-error">{error}</div>}<button disabled={busy} className="button primary full">{busy?'Please wait…':isLogin?'Sign in':'Create account'} <ArrowRight size={17}/></button></form>
      <div className="auth-switch">{isLogin?"Don't have an account?":"Already have an account?"} <Link to={isLogin?'/register':'/login'}>{isLogin?'Create one':'Sign in'}</Link></div><div className="auth-privacy"><ShieldCheck size={16}/> Your account and uploaded brochures are private.</div>
    </div></section>
  </div>;
}
