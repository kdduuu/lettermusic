from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from backend.app.schemas_conta import ContaPrivada, AtualizarContaEntrada


@pytest.mark.parametrize("email", ["danielr@example.invalid", "listener@example.com"])
def test_conta_privada_serializa_email_persistido(email):
    usuario = SimpleNamespace(
        id=1, username="listener", nome_exibicao="Listener",
        email=email, email_confirmado=True,
        senha_hash="nao_deve_ser_exposta",
    )
    conta = ContaPrivada.model_validate(usuario)
    assert conta.model_dump() == {
        "id": 1, "username": "listener", "nome_exibicao": "Listener",
        "email": email, "email_confirmado": True,
    }


def test_atualizacao_conta_continua_validando_nome():
    with pytest.raises(ValidationError):
        AtualizarContaEntrada(nome_exibicao="  ")
    assert AtualizarContaEntrada(nome_exibicao=" Listener ").nome_exibicao == "Listener"
