"use strict";
/* Biblioteca básica DDCA/GURPS semeada (mesmo conteúdo do desktop,
   gurps/bibliotecas.py:biblioteca_basica). Removida, não volta sozinha. */
window.BIBLIOTECA_BASICA = {
 "formato": "escudo-biblioteca",
 "versao": 1,
 "biblioteca": {
  "nome": "Biblioteca básica DDCA/GURPS",
  "descricao": "Itens de campo, perícias comuns, traços frequentes e pacotes de arquétipo para agentes do Departamento de Coisas Anormais. Edite, desative ou remova à vontade.",
  "autor": "Escudo do Mestre",
  "versao": "1.0",
  "ativa": true,
  "itens": [
   {
    "nome": "Lanterna tática",
    "peso": 0.3,
    "custo": 40.0,
    "quantidade": 1,
    "descricao": "Feixe forte e curto; aguenta queda e chuva.",
    "id": "978078c6-81fc-4613-9248-9bbcc8241039"
   },
   {
    "nome": "Kit de coleta de evidências",
    "peso": 1.5,
    "custo": 120.0,
    "quantidade": 1,
    "descricao": "Luvas, sacos numerados, pinças, fita e etiquetas.",
    "id": "3d3c5b51-52d3-42c1-ab8c-64cd0701bc42"
   },
   {
    "nome": "Rádio comunicador",
    "peso": 0.5,
    "custo": 150.0,
    "quantidade": 1,
    "descricao": "Alcance urbano; canal cifrado da equipe.",
    "id": "8d79d6e2-a73d-4434-be49-32514561fda3"
   },
   {
    "nome": "Mochila de campo",
    "peso": 1.0,
    "custo": 80.0,
    "quantidade": 1,
    "descricao": "Compartimentos para equipamento e amostras.",
    "id": "5284936f-6335-4250-8c2f-5e7fde3f16f0"
   },
   {
    "nome": "Kit de primeiros socorros",
    "peso": 1.0,
    "custo": 50.0,
    "quantidade": 1,
    "descricao": "Curativos, antisséptico e material de imobilização.",
    "id": "53406998-56be-46ad-a5a5-ca0eb1af74cd"
   },
   {
    "nome": "Gravador digital",
    "peso": 0.1,
    "custo": 60.0,
    "quantidade": 1,
    "descricao": "Registra depoimentos e sons do local.",
    "id": "6254f33b-f836-4b47-a417-45f317238904"
   },
   {
    "nome": "Corda de escalada (15 m)",
    "peso": 2.5,
    "custo": 90.0,
    "quantidade": 1,
    "descricao": "Para descidas, resgates e amarrações.",
    "id": "e8193a00-49d9-4fbb-a5f9-79aabd966e64"
   },
   {
    "nome": "Cantil (1 L)",
    "peso": 1.1,
    "custo": 15.0,
    "quantidade": 1,
    "descricao": "Água para uma noite de campo.",
    "id": "a0936f64-1a45-46f7-8b46-94173008a4ff"
   }
  ],
  "pericias": [
   {
    "nome": "Investigação",
    "atributo": "IQ",
    "dificuldade": "Média",
    "pontos": 4,
    "descricao": "Coletar e cruzar pistas de um caso.",
    "id": "abf6174d-5c4e-43b6-bee3-3ae11bcff334"
   },
   {
    "nome": "Observação",
    "atributo": "Percepção",
    "dificuldade": "Média",
    "pontos": 4,
    "descricao": "Notar detalhes e vigiar sem ser visto.",
    "id": "f5e9511d-8571-482d-b039-17bf578fb885"
   },
   {
    "nome": "Ocultismo",
    "atributo": "IQ",
    "dificuldade": "Média",
    "pontos": 2,
    "descricao": "Lendas, rituais e simbologia anômala.",
    "id": "d76f5a64-1b51-431e-b65c-e88489dc020a"
   },
   {
    "nome": "Primeiros Socorros",
    "atributo": "IQ",
    "dificuldade": "Fácil",
    "pontos": 2,
    "descricao": "Estabilizar feridos até ajuda chegar.",
    "id": "9e37eabc-4950-4f60-b4f1-ebd1200ace48"
   },
   {
    "nome": "Furtividade",
    "atributo": "DX",
    "dificuldade": "Média",
    "pontos": 4,
    "descricao": "Mover-se sem chamar atenção.",
    "id": "099526b7-b10f-4be6-a715-ccd7aa505641"
   },
   {
    "nome": "Interrogatório",
    "atributo": "IQ",
    "dificuldade": "Média",
    "pontos": 2,
    "descricao": "Extrair o que a testemunha sabe.",
    "id": "274a2625-054a-4860-a1c1-55f5ed71079f"
   },
   {
    "nome": "Condução (automóvel)",
    "atributo": "DX",
    "dificuldade": "Média",
    "pontos": 2,
    "descricao": "Dirigir sob pressão.",
    "id": "00660d9e-bdae-4526-9763-22271ebf75f7"
   },
   {
    "nome": "Briga",
    "atributo": "DX",
    "dificuldade": "Fácil",
    "pontos": 2,
    "descricao": "Socos, chutes e agarrões sem técnica formal.",
    "id": "c433eb8e-425c-4e15-9672-aee03d039716"
   }
  ],
  "vantagens": [
   {
    "nome": "Patrono (DDCA)",
    "pontos": 15,
    "descricao": "O Departamento fornece apoio, cobertura e recursos.",
    "id": "117dbe34-44c8-4991-9de0-c06e2d36a97b"
   },
   {
    "nome": "Contatos na polícia local",
    "pontos": 5,
    "descricao": "Alguém dentro da corporação que repassa informações.",
    "id": "003b0348-c792-43fd-9a37-6f2e027e8065"
   },
   {
    "nome": "Sorte",
    "pontos": 15,
    "descricao": "Uma vez por hora de jogo, refaça uma rolagem ruim.",
    "id": "d78780c2-d23c-4e8c-ade4-bfdd66eea9f6"
   },
   {
    "nome": "Reflexos em Combate",
    "pontos": 15,
    "descricao": "Reage primeiro e se defende melhor sob surpresa.",
    "id": "f8f885fd-f5fc-4a92-8ecd-24195d24753e"
   },
   {
    "nome": "Memória Eidética",
    "pontos": 5,
    "descricao": "Lembra detalhes vistos uma única vez.",
    "id": "e524d9bf-5866-4039-a6b4-f73dd92689cf"
   }
  ],
  "desvantagens": [
   {
    "nome": "Dever (DDCA)",
    "pontos": -10,
    "descricao": "Ordens do Departamento vêm antes da vida pessoal.",
    "id": "47fd68c0-2cae-4b49-b26b-4f612b89ddc3"
   },
   {
    "nome": "Segredo (trabalho real)",
    "pontos": -10,
    "descricao": "Se a verdade vazar, a carreira e a cobertura acabam.",
    "id": "af938c64-c1b9-4451-8cb1-6b519ff14a52"
   },
   {
    "nome": "Curiosidade",
    "pontos": -5,
    "descricao": "Precisa investigar o que não devia.",
    "id": "43c69634-4c63-43e8-ab5d-6853234b6a8f"
   },
   {
    "nome": "Insônia",
    "pontos": -10,
    "descricao": "Noites mal dormidas cobram preço em campo.",
    "id": "649430ce-545f-4574-9319-9ed267f0bd66"
   },
   {
    "nome": "Fobia (escuridão)",
    "pontos": -10,
    "descricao": "O escuro total trava; luz fraca incomoda.",
    "id": "bc46c4e9-e5de-4979-99ee-4aca39b01e01"
   }
  ],
  "armas": [
   {
    "nome": "Cassetete retrátil",
    "categoria": "Corpo a corpo",
    "peso": 0.5,
    "custo": 40.0,
    "carregada": true,
    "equipada": true,
    "perfis": [
     {
      "nome": "Golpe",
      "dano": "GeB",
      "tipo_dano": "cr",
      "pericia_id": null,
      "nh_manual": 10,
      "aparar_mod": 0,
      "id": "0baac32e-7a6a-49ee-9b88-4339d5d3901f"
     }
    ],
    "acc": 0,
    "cdt": 1,
    "rcl": 1,
    "alcance": "C",
    "maos": 1,
    "descricao": "Contenção discreta; cabe no bolso do casaco.",
    "id": "826cb829-babe-4de1-9b15-cc766256c73e"
   },
   {
    "nome": "Faca de campo",
    "categoria": "Corpo a corpo",
    "peso": 0.3,
    "custo": 60.0,
    "carregada": true,
    "equipada": true,
    "perfis": [
     {
      "nome": "Corte",
      "dano": "GdP-1",
      "tipo_dano": "cut",
      "pericia_id": null,
      "nh_manual": 10,
      "aparar_mod": -1,
      "id": "073ab2ee-937b-4e62-a50b-5232b3c06387"
     },
     {
      "nome": "Ponta",
      "dano": "GdP",
      "tipo_dano": "imp",
      "pericia_id": null,
      "nh_manual": 10,
      "aparar_mod": -1,
      "id": "e561d7ae-26e2-4b90-9489-18242e7dca12"
     }
    ],
    "acc": 0,
    "cdt": 1,
    "rcl": 1,
    "alcance": "C",
    "maos": 1,
    "descricao": "Ferramenta e último recurso.",
    "id": "8d8b3b9c-28ef-4641-80b9-0e8d0253fb04"
   },
   {
    "nome": "Pistola de serviço",
    "categoria": "Arma de fogo",
    "peso": 1.0,
    "custo": 600.0,
    "carregada": true,
    "equipada": true,
    "perfis": [
     {
      "nome": "Tiro",
      "dano": "2d+2",
      "tipo_dano": "pi",
      "pericia_id": null,
      "nh_manual": 10,
      "aparar_mod": null,
      "id": "8c098851-aefa-4ffa-9c7a-e2f908f8ea40"
     }
    ],
    "acc": 2,
    "cdt": 3,
    "rcl": 2,
    "alcance": "150",
    "maos": 1,
    "descricao": "Arma padrão de agente autorizado.",
    "id": "2d6c2309-a4b3-47f6-99e5-f57edacc98ff"
   },
   {
    "nome": "Espingarda de contenção",
    "categoria": "Arma de fogo",
    "peso": 3.5,
    "custo": 500.0,
    "carregada": true,
    "equipada": true,
    "perfis": [
     {
      "nome": "Tiro",
      "dano": "1d+1",
      "tipo_dano": "pi",
      "pericia_id": null,
      "nh_manual": 10,
      "aparar_mod": null,
      "id": "222c4c1c-9808-4860-9f89-20326d5f4eac"
     }
    ],
    "acc": 3,
    "cdt": 2,
    "rcl": 1,
    "alcance": "40",
    "maos": 2,
    "descricao": "Munição de impacto para conter sem matar.",
    "id": "05c2667d-a076-42bb-9349-2d802e1f69c0"
   }
  ],
  "armaduras": [
   {
    "nome": "Colete balístico leve",
    "peso": 4.0,
    "custo": 400.0,
    "carregada": true,
    "equipada": true,
    "camada": 0,
    "protecoes": [
     {
      "local": "Tronco",
      "rd": 8,
      "rd_secundaria": 2,
      "tipos_secundarios": [
       "cr"
      ],
      "flexivel": true
     }
    ],
    "cobertura": "Só torso",
    "rd_geral": null,
    "rd_geral_flexivel": false,
    "descricao": "Para sob o casaco; fraco contra impacto direto.",
    "id": "33b79a0c-9e5d-4bb9-81b2-bf5c93214681"
   },
   {
    "nome": "Jaqueta reforçada",
    "peso": 3.0,
    "custo": 250.0,
    "carregada": true,
    "equipada": true,
    "camada": 0,
    "protecoes": [
     {
      "local": "Tronco",
      "rd": 2,
      "rd_secundaria": null,
      "tipos_secundarios": [
       "cr"
      ],
      "flexivel": true
     }
    ],
    "cobertura": "Torso, virilha, braços e pernas",
    "rd_geral": null,
    "rd_geral_flexivel": false,
    "descricao": "Tecido técnico com placas leves.",
    "id": "4fab46f7-81fe-4051-ac82-732bc7349bb7"
   },
   {
    "nome": "Traje de contenção (RD geral)",
    "peso": 13.0,
    "custo": 550.0,
    "carregada": true,
    "equipada": true,
    "camada": 0,
    "protecoes": [],
    "cobertura": "RD geral (corpo todo)",
    "rd_geral": 4,
    "rd_geral_flexivel": true,
    "descricao": "Proteção uniforme no corpo todo, sem peça separada.",
    "id": "c7de1995-7a9c-4ff0-af64-777cf6439fb6"
   }
  ],
  "pacotes": [
   {
    "id": "df77b002-ca69-413c-910b-40c578ce8a9c",
    "nome": "Agente de campo",
    "descricao": "Quem entra primeiro: observa, registra e sai vivo.",
    "tracos": [
     {
      "nome": "Patrono (DDCA)",
      "pontos": 15,
      "descricao": "",
      "tipo": "Vantagem"
     },
     {
      "nome": "Dever (DDCA)",
      "pontos": -10,
      "descricao": "",
      "tipo": "Desvantagem"
     }
    ],
    "pericias": [
     {
      "nome": "Observação",
      "atributo": "Percepção",
      "dificuldade": "Média",
      "pontos": 4,
      "descricao": ""
     },
     {
      "nome": "Furtividade",
      "atributo": "DX",
      "dificuldade": "Média",
      "pontos": 4,
      "descricao": ""
     },
     {
      "nome": "Briga",
      "atributo": "DX",
      "dificuldade": "Fácil",
      "pontos": 2,
      "descricao": ""
     }
    ],
    "itens": [
     {
      "nome": "Lanterna tática",
      "peso": 0.3,
      "custo": 40.0,
      "quantidade": 1,
      "descricao": ""
     },
     {
      "nome": "Rádio comunicador",
      "peso": 0.5,
      "custo": 150.0,
      "quantidade": 1,
      "descricao": ""
     },
     {
      "nome": "Mochila de campo",
      "peso": 1.0,
      "custo": 80.0,
      "quantidade": 1,
      "descricao": ""
     }
    ]
   },
   {
    "id": "d4beb8fb-1edc-4288-8ef6-4f0148322fed",
    "nome": "Investigador",
    "descricao": "Reconstrói o caso a partir de pistas e depoimentos.",
    "tracos": [
     {
      "nome": "Memória Eidética",
      "pontos": 5,
      "descricao": "",
      "tipo": "Vantagem"
     },
     {
      "nome": "Curiosidade",
      "pontos": -5,
      "descricao": "",
      "tipo": "Desvantagem"
     }
    ],
    "pericias": [
     {
      "nome": "Investigação",
      "atributo": "IQ",
      "dificuldade": "Média",
      "pontos": 4,
      "descricao": ""
     },
     {
      "nome": "Interrogatório",
      "atributo": "IQ",
      "dificuldade": "Média",
      "pontos": 2,
      "descricao": ""
     },
     {
      "nome": "Ocultismo",
      "atributo": "IQ",
      "dificuldade": "Média",
      "pontos": 2,
      "descricao": ""
     }
    ],
    "itens": [
     {
      "nome": "Kit de coleta de evidências",
      "peso": 1.5,
      "custo": 120.0,
      "quantidade": 1,
      "descricao": ""
     },
     {
      "nome": "Gravador digital",
      "peso": 0.1,
      "custo": 60.0,
      "quantidade": 1,
      "descricao": ""
     }
    ]
   },
   {
    "id": "3889234d-facc-4742-b597-576c9eb3d799",
    "nome": "Suporte e contenção",
    "descricao": "Cuida da equipe, do perímetro e da saída limpa.",
    "tracos": [
     {
      "nome": "Contatos na polícia local",
      "pontos": 5,
      "descricao": "",
      "tipo": "Vantagem"
     },
     {
      "nome": "Segredo (trabalho real)",
      "pontos": -10,
      "descricao": "",
      "tipo": "Desvantagem"
     }
    ],
    "pericias": [
     {
      "nome": "Primeiros Socorros",
      "atributo": "IQ",
      "dificuldade": "Fácil",
      "pontos": 2,
      "descricao": ""
     },
     {
      "nome": "Condução (automóvel)",
      "atributo": "DX",
      "dificuldade": "Média",
      "pontos": 2,
      "descricao": ""
     }
    ],
    "itens": [
     {
      "nome": "Kit de primeiros socorros",
      "peso": 1.0,
      "custo": 50.0,
      "quantidade": 1,
      "descricao": ""
     },
     {
      "nome": "Corda de escalada (15 m)",
      "peso": 2.5,
      "custo": 90.0,
      "quantidade": 1,
      "descricao": ""
     },
     {
      "nome": "Cantil (1 L)",
      "peso": 1.1,
      "custo": 15.0,
      "quantidade": 1,
      "descricao": ""
     }
    ]
   }
  ],
  "id": "biblioteca-basica-ddca"
 }
};
