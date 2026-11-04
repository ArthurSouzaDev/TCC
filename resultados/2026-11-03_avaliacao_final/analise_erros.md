# Análise dos casos parciais

Execução: `resultados/2026-11-03_avaliacao_final` (100 arquivos)

## Estado por classe real

| estado | classe | n |
|---|---|---|
| concluido | seguro | 2 |
| parcial | seguro | 48 |
| parcial | vulnerável | 50 |

## Arquivos afetados por cada limitação (um arquivo pode ter várias)

| limitação | arquivos |
|---|---|
| construção não analisada: if | 79 |
| origem da consulta indeterminada em destino: execute | 19 |
| origem da consulta indeterminada em destino: prepareStatement | 18 |
| construção não analisada: while | 14 |
| construção não analisada: switch | 13 |
| origem da consulta indeterminada em destino: executeUpdate | 11 |
| origem da consulta indeterminada em destino: addBatch | 10 |
| construção não analisada: for | 9 |
| origem da consulta indeterminada em destino: executeQuery | 1 |

## Primeira limitação de cada arquivo

| limitação | arquivos |
|---|---|
| construção não analisada: if | 75 |
| construção não analisada: while | 13 |
| construção não analisada: switch | 3 |
| construção não analisada: for | 2 |
| origem da consulta indeterminada em destino: addBatch | 2 |
| origem da consulta indeterminada em destino: prepareStatement | 1 |
| origem da consulta indeterminada em destino: execute | 1 |
| origem da consulta indeterminada em destino: executeUpdate | 1 |
