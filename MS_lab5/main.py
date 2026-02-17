import pygame
import numpy as np

# Initialize Pygame
pygame.init()

# Define simulation window dimensions
WINDOW_WIDTH, WINDOW_HEIGHT = 800, 600
screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
pygame.display.set_caption('Boids Simulation with Pygame')

# Define clock to control frame rate
clock = pygame.time.Clock()
FPS = 60  # Frames per second

# Define colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)

# Minimal Pygame loop to keep the window open
running = True
while running:
    clock.tick(FPS)  # Maintain frame rate

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    screen.fill(BLACK)  # Fill the screen with black
    pygame.display.flip()  # Update the display

pygame.quit()

