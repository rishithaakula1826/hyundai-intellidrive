export interface User { id: number; email: string; display_name?: string | null; created_at: string }
export interface DocumentItem { id: number; file_name: string; vehicle_name: string; version: number; is_active: boolean; upload_date: string; processing_status: 'uploaded'|'processing'|'processed'|'failed'; error_message?: string|null; page_count?: number|null; chunk_count?: number|null }
export interface Source { document_id: number; document_name: string; vehicle_name: string; page_number: number; section?: string|null; excerpt: string }
export interface ChatMessage { id?: number; role: 'user'|'assistant'; content: string; sources?: Source[]; intent?: string; created_at?: string }
export interface Conversation { id: number; title: string; created_at: string; updated_at: string }
