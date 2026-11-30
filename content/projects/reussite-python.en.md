---
title: 'Réussite des alliances: a card game in Python'
summary: Python program for the "réussite des alliances" solitaire with 32 or 52 cards, in manual and automatic modes, with a Tkinter interface, simulations and Matplotlib charts.
year: '2022'
context: First-year Mathematics and Computer Science · Université Clermont Auvergne
order: 5
featured: false
tags:
- Python
- Tkinter
- Matplotlib
- LaTeX
links:
- label: Project code and documents on GitHub
  url: https://github.com/lucas-lesage/Projet_L1/tree/main/projet_informatique
figures:
- src: img/l1/reussite-stats.png
  alt: 'Dot chart: number of piles at the end of each of the 3,000 simulated games with 32 cards, with a red line for the mean.'
  caption: Number of piles at the end of each game for a simulation of 3,000 games with 32 cards; the red line shows the mean.
  rights: false
- src: img/l1/reussite-proba.png
  alt: Blue curve of the distribution of the final number of piles over 300 games with 32 cards, compared with a red normal density curve.
  caption: Distribution of the final number of piles for a simulation of 300 games with 32 cards (blue curve), compared with a normal density function (red curve).
  rights: false
---

## Context

Spring 2022 project, in the first year of the Mathematics and Computer Science bachelor's degree at Université Clermont Auvergne, done as a pair with Florian Berger.

## Objective

To program in Python the "réussite des alliances" (also called "la poussette"), a solitaire card game played with 32 or 52 cards: when a card is surrounded by cards of the same value or the same suit colour, it is moved onto its left neighbour.

## My contribution

We worked as a pair, discussing and improving the functions together. I designed in particular the statistics and probability functions (simulations and charts), the loading and saving of a game, and the checking of a draw pile.

## Methods and techniques

- Python, with a Tkinter interface.
- Manual mode and automatic mode.
- Simulations and Matplotlib charts.
- Report written in LaTeX.

## Results

A complete program, with game simulations and charts of the number of piles obtained, shown below.

<!-- figures -->

## Skills used

- Python programming
- Graphical interface with Tkinter
- Simulations and charts with Matplotlib
- Writing a report in LaTeX
- Working as a pair
