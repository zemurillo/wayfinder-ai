"""Interfaces de persistencia do historico."""
from abc import ABC, abstractmethod
from typing import List, Dict, Any

class HistoricoRepositoryInterface(ABC):
    """Porta de saída: define a interface abstrata para persistência de conversas."""
    
    @abstractmethod
    def salvar_mensagem(self, session_id: str, role: str, content: str) -> None:
        """Salva uma mensagem no histórico da sessão."""
        pass

    @abstractmethod
    def obter_historico(self, session_id: str) -> List[Dict[str, Any]]:
        """Recupera todo o histórico de mensagens de uma determinada sessão."""
        pass