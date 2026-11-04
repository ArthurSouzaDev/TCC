# Análise dos casos parciais

Execução: `resultados/2026-11-03_xss_avaliacao_final` (100 arquivos)

## Estado por classe real

| estado | classe | n |
|---|---|---|
| parcial | seguro | 50 |
| parcial | vulnerável | 50 |

## Arquivos afetados por cada limitação (um arquivo pode ter várias)

| limitação | arquivos |
|---|---|
| construção não analisada: if | 85 |
| origem da consulta indeterminada em destino: getWriter | 83 |
| construção não analisada: while | 14 |
| origem da consulta indeterminada em destino: format | 7 |
| construção não analisada: switch | 4 |

## Primeira limitação de cada arquivo

| limitação | arquivos |
|---|---|
| construção não analisada: if | 71 |
| construção não analisada: while | 14 |
| origem da consulta indeterminada em destino: getWriter | 14 |
| origem da consulta indeterminada em destino: format | 1 |
