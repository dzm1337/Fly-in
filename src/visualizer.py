import pygame
import sys
from src.graph import Graph


def run_visualizer(graph: Graph):
    pygame.init()
    pygame.font.init()

     
    WIDTH, HEIGHT = 1200, 800
    screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
    pygame.display.set_caption("Fly-In")

    font = pygame.font.SysFont("Arial", 14, bold=True)
    clock = pygame.time.Clock()

     
    zoom = 40.0   
    offset_x = 200.0   
    offset_y = 200.0   
    dragging = False   

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

             
            elif event.type == pygame.VIDEORESIZE:
                WIDTH, HEIGHT = event.w, event.h
                screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)

             
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 4:   
                    zoom *= 1.1
                elif event.button == 5:   
                    zoom /= 1.1
                elif event.button == 1:   
                    dragging = True

            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == 1:
                    dragging = False

             
            elif event.type == pygame.MOUSEMOTION:
                if dragging:
                    dx, dy = event.rel
                    offset_x += dx
                    offset_y += dy

         
        screen.fill((30, 30, 30))

         
        for z1_name, neighbors in graph.adjacency_list.items():
            z1 = graph.zones[z1_name]
            p1_x = int(z1.coords[0] * zoom + offset_x)
            p1_y = int(z1.coords[1] * zoom + offset_y)

            for z2_name in neighbors:
                z2 = graph.zones[z2_name]
                p2_x = int(z2.coords[0] * zoom + offset_x)
                p2_y = int(z2.coords[1] * zoom + offset_y)

                pygame.draw.line(screen, (80, 80, 80), (p1_x, p1_y), (p2_x, p2_y), 2)

         
        for name, zone in graph.zones.items():
            zx = int(zone.coords[0] * zoom + offset_x)
            zy = int(zone.coords[1] * zoom + offset_y)

            if zone == graph.start_zone:
                color = (46, 204, 113)   
            elif zone == graph.end_zone:
                color = (231, 76, 60)   
            else:
                color = (52, 152, 219)   

             
            pygame.draw.circle(screen, color, (zx, zy), 15)
             
            pygame.draw.circle(screen, (0, 0, 0), (zx, zy), 15, 2)

             
            text = font.render(name, True, (240, 240, 240))
            screen.blit(text, (zx - 15, zy - 35))

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()
