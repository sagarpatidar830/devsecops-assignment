import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider } from './AuthContext.jsx';
import ProtectedRoute from './components/ProtectedRoute.jsx';
import Layout from './components/Layout.jsx';

import Login from './pages/Login.jsx';
import Register from './pages/Register.jsx';
import Dashboard from './pages/Dashboard.jsx';
import OrderDetail from './pages/OrderDetail.jsx';
import NewTicket from './pages/NewTicket.jsx';
import TicketChat from './pages/TicketChat.jsx';
import TicketList from './pages/TicketList.jsx';
import TicketDetail from './pages/TicketDetail.jsx';
import EscalationReview from './pages/EscalationReview.jsx';

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route element={<Layout />}>
            {/* Customer routes */}
            <Route path="/" element={
              <ProtectedRoute roles={['customer']}>
                <Dashboard />
              </ProtectedRoute>
            } />
            <Route path="/orders/:id" element={
              <ProtectedRoute roles={['customer']}>
                <OrderDetail />
              </ProtectedRoute>
            } />
            <Route path="/tickets/new" element={
              <ProtectedRoute roles={['customer']}>
                <NewTicket />
              </ProtectedRoute>
            } />
            <Route path="/tickets/:id/chat" element={
              <ProtectedRoute roles={['customer']}>
                <TicketChat />
              </ProtectedRoute>
            } />
            {/* Staff routes */}
            <Route path="/staff" element={
              <ProtectedRoute roles={['agent', 'admin']}>
                <TicketList />
              </ProtectedRoute>
            } />
            <Route path="/staff/tickets/:id" element={
              <ProtectedRoute roles={['agent', 'admin']}>
                <TicketDetail />
              </ProtectedRoute>
            } />
            <Route path="/staff/escalations/:id" element={
              <ProtectedRoute roles={['agent', 'admin']}>
                <EscalationReview />
              </ProtectedRoute>
            } />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
