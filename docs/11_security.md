# 11 — Segurança e DevSecOps

## 1. Dados sensíveis
| Dado | Sensibilidade | Proteção |
|------|---------------|----------|
| Identificação do veículo (placa/prefixo) | Média | Acesso apenas autenticado |
| `motorista_id` (referência a pessoa) | Alta (LGPD) | Apenas o identificador é guardado; dados pessoais ficam no módulo RH |
| Origem/destino de cargas | Média | Acesso autenticado e autorizado |
| Segredos (senha do banco, chave JWT, RabbitMQ) | Crítica | Variáveis de ambiente, nunca versionados |

## 2. Autenticação
JWT assinado (HS256 no projeto acadêmico), expiração curta, enviado em `Authorization: Bearer`.

## 3. Autorização por perfil
| Perfil | Permissões |
|--------|-----------|
| ADMIN | Tudo |
| DESPACHANTE | Rotas e viagens; leitura de veículos |
| OPERADOR | Manutenção e status de veículos; leitura |

## 4. Proteção das APIs
- Validação de entrada com schemas (Pydantic) e consultas parametrizadas (sem SQL concatenado).
- CORS restrito às origens do frontend.
- Limite de taxa (rate limit) no gateway/aplicação.
- TLS em ambientes reais; em desenvolvimento, via compose local.
- Mensagens de erro sem detalhes internos.

## 5. DevSecOps na pipeline
| Ferramenta | Função |
|-----------|--------|
| **Trivy** | Varredura de vulnerabilidades em dependências e imagem Docker |
| **SonarQube** | Qualidade e análise estática do código |
| Lint (ruff/flake8) | Padronização e erros comuns |
| `.gitignore` e secrets | Impedir `.env` e chaves no repositório |

## 6. Ameaças consideradas (resumo)
| Ameaça | Mitigação |
|--------|-----------|
| Acesso não autorizado | JWT + perfis |
| Injeção SQL | ORM/consultas parametrizadas |
| Evento forjado na fila | Credenciais RabbitMQ por serviço, validação do envelope |
| Vazamento de segredos | Variáveis de ambiente e GitHub Secrets |
