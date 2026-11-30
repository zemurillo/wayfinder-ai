"""Adaptador para persistencia de dados no Supabase."""
import os
from typing import List, Dict, Any
from supabase import create_client, Client
from api.ports.repositories import HistoricoRepositoryInterface

class SupabaseHistoricoRepository(HistoricoRepositoryInterface):
    """Adaptador de saída: conecta o contrato da Porta à infraestrutura do Supabase."""
    
    def __init__(self):
        url = os.getenv("SUPABASE_URL", "")
        key = os.getenv("SUPABASE_KEY", "")
        if url and key:
            self.client: Client = create_client(url, key)
        else:
            self.client = None

    def salvar_mensagem(self, session_id: str, role: str, content: str) -> None:
        if not self.client:
            return  # Fallback caso variáveis não estejam configuradas em dev local
        
        self.client.table("chat_history").insert({
            "session_id": session_id,
            "role": role,
            "content": content
        }).execute()

    def obter_historico(self, session_id: str) -> List[Dict[str, Any]]:
        if not self.client:
            return []
        
        response = self.client.table("chat_history") \
            .select("role, content, created_at") \
            .eq("session_id", session_id) \
            .order("created_at", desc=False) \
            .execute()
        
        return response.data