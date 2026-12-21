from pydantic import BaseModel, ConfigDict, Field, field_validator


class ContaPrivada(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    nome_exibicao: str
    # Leitura de um valor ja persistido: inclui contas de demonstracao
    # com dominios intencionalmente nao entregaveis (.invalid).
    # A validacao dos e-mails recebidos no cadastro permanece inalterada.
    email: str
    email_confirmado: bool


class AtualizarContaEntrada(BaseModel):
    nome_exibicao: str = Field(min_length=2, max_length=80)

    @field_validator("nome_exibicao")
    @classmethod
    def limpar_nome(cls, nome):
        nome = nome.strip()
        if len(nome) < 2:
            raise ValueError("Informe um nome de exibicao valido.")
        return nome


class AlterarSenhaEntrada(BaseModel):
    senha_atual: str = Field(min_length=1, max_length=128)
    senha_nova: str = Field(min_length=12, max_length=128)


class ExcluirContaEntrada(BaseModel):
    senha_atual: str = Field(min_length=1, max_length=128)
