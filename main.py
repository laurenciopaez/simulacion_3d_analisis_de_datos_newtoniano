import pygame
import sys
import math
import random
import numpy as np
from collections import Counter
import csv
import json

pygame.init()

#pantalla
WIDTH, HEIGHT = 1200, 800

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Simulador de fluidos")

#Reloj
clock = pygame.time.Clock()

#### Parametros fisicos ####
GRAVITY = 9.81
PARTICLE_RADIUS = 8
MAX_PARTICLES = 2000
VELOCITY_THRESHOLD = 0.01
VISCOUS_COEFF = 0.0006 # Coeficiente de viscosidad
RESTITUTION = 0.73 # Pierde 30% de la energia al chocar
ENERGY_THRESHOLD = 0.001 # energia minima para detener la particula
# Variables globales de cámara
cam_x, cam_y, cam_z = WIDTH/2, HEIGHT/2, -300  # cámara detrás del cubo
# ángulos de rotación de la cámara (radianes)
cam_rot_x, cam_rot_y = 0, 0
cam_f = 200  # factor de perspectiva (distancia focal)
transit_times = []

# Función para dibujar texto
def draw_text(text, font_size, x, y, color=(255, 255, 255)):
    font = pygame.font.Font(None, font_size)
    text_surface = font.render(text, True, color)
    screen.blit(text_surface, (x, y))

def project(particle):
    cx = (container.x_min + container.x_max)/2
    cy = (container.y_min + container.y_max)/2
    cz = (container.z_min + container.z_max)/2
    # convertir posición relativa a la cámara
    dx = particle.x - cam_x -cx
    dy = particle.y - cam_y - cy
    dz = particle.z - cam_z -cz
    # rotación en X
    dy_rot = dy * math.cos(cam_rot_x) - dz * math.sin(cam_rot_x)
    dz_rot = dy * math.sin(cam_rot_x) + dz * math.cos(cam_rot_x)
    dy, dz = dy_rot, dz_rot

    # rotación en Y
    dx_rot = dx * math.cos(cam_rot_y) + dz * math.sin(cam_rot_y)
    dz_rot = -dx * math.sin(cam_rot_y) + dz * math.cos(cam_rot_y)
    dx, dz = dx_rot, dz_rot

        # proyección en perspectiva
    f = cam_f / (cam_f + dz)
    screen_x = int(WIDTH/2 + dx * f)
    screen_y = int(HEIGHT/2 + dy * f)
    size = max(1, int(particle.radius * f))
    return screen_x, screen_y, size

# ---------------------- CLASES ---------

class Container:
    def __init__(self, x_min, x_max, y_min, y_max, z_min, z_max, entry_range, exit_range):
        self.x_min, self.x_max = x_min, x_max
        self.y_min, self.y_max = y_min, y_max
        self.z_min, self.z_max = z_min, z_max
        self.entry_range = entry_range # (x_min, x_max)
        self.exit_range = exit_range # (x_min, x_max)

    def check_wall_collision(self, particle):
        if particle.x - particle.radius < self.x_min:
            particle.x = self.x_min + particle.radius
            particle.vx = -particle.vx * RESTITUTION
        if particle.x + particle.radius > self.x_max:
            particle.x = self.x_max - particle.radius
            particle.vx = -particle.vx * RESTITUTION
        if particle.y - particle.radius < self.y_min:
            particle.y = self.y_min + particle.radius
            particle.vy = -particle.vy * RESTITUTION
        if particle.y + particle.radius > self.y_max:
            particle.y = self.y_max - particle.radius
            particle.vy = -particle.vy * RESTITUTION
             # detener si la velocidad es muy pequeña
            if abs(particle.vy) < VELOCITY_THRESHOLD:
                particle.vy = 0
                particle.vx = 0
                particle.stopped = True
        if particle.z - particle.radius < self.z_min:
            particle.z = self.z_min + particle.radius
            particle.vz = -particle.vz * RESTITUTION
        if particle.z + particle.radius > self.z_max:
            particle.z = self.z_max - particle.radius
            particle.vz = -particle.vz * RESTITUTION


    def is_in_exit(self, particle):
        """
        Verifica si la partícula llegó a la salida circular (agujero en la base).
        """
        # centro del círculo de salida
        cx = (self.exit_range[0] + self.exit_range[1]) / 2
        cz = (self.z_min + self.z_max) / 2
        r = (self.exit_range[1] - self.exit_range[0]) / 2

        # condición en Y: debe estar en la base
        in_y = (self.y_max - particle.radius <= particle.y <= self.y_max)

        # condición circular en X–Z
        dx = particle.x - cx
        dz = particle.z - cz
        in_circle = (dx*dx + dz*dz) <= r*r

        return in_y and in_circle
    
    def get_entry_position(self):
        # centro del agujero en la cara superior
        cx = (self.entry_range[0] + self.entry_range[1]) / 2
        cz = (self.z_min + self.z_max) / 2
        r = (self.entry_range[1] - self.entry_range[0]) / 2

        # coordenadas polares
        theta = random.uniform(0, 2*math.pi)
        radius = r * math.sqrt(random.random())  # uniforme en el área

        x = cx + radius * math.cos(theta)
        z = cz + radius * math.sin(theta)
        y = self.y_min - 5
        return x, y, z
    

    def draw(self, screen):
        # 8 esquinas del cubo
        corners = [
            (self.x_min, self.y_min, self.z_min),
            (self.x_max, self.y_min, self.z_min),
            (self.x_min, self.y_max, self.z_min),
            (self.x_max, self.y_max, self.z_min),
            (self.x_min, self.y_min, self.z_max),
            (self.x_max, self.y_min, self.z_max),
            (self.x_min, self.y_max, self.z_max),
            (self.x_max, self.y_max, self.z_max),
        ]

        # proyectar cada esquina
        projected = [project(Particle(x, y, z, 0, 0, 0, radius=1)) for x, y, z in corners]

        # aristas del cubo
        edges = [
            (0,1), (1,3), (3,2), (2,0),  # cara z_min
            (4,5), (5,7), (7,6), (6,4),  # cara z_max
            (0,4), (1,5), (2,6), (3,7)   # conexiones verticales
        ]

        # dibujar aristas
        for i,j in edges:
            pygame.draw.line(screen, (200,200,200), projected[i][:2], projected[j][:2], 2)

    # ---- Dibujar entrada circular en 3D ----
        cx = (self.entry_range[0] + self.entry_range[1]) / 2
        cz = (self.z_min + self.z_max) / 2
        y = self.y_min  # en la tapa superior
        r = (self.entry_range[1] - self.entry_range[0]) / 2

        # aproximamos el círculo con varios puntos proyectados
        num_segments = 24
        points = []
        for i in range(num_segments):
            theta = 2 * math.pi * i / num_segments
            x = cx + r * math.cos(theta)
            z = cz + r * math.sin(theta)
            sx, sy, _ = project(Particle(x, y, z, 0, 0, 0, radius=1))
            points.append((sx, sy))

        pygame.draw.polygon(screen, (0, 255, 0), points, 2)  # contorno verde

        # ---- Dibujar salida circular en 3D ----
        cx = (self.exit_range[0] + self.exit_range[1]) / 2
        cz = (self.z_min + self.z_max) / 2
        y = self.y_max   # en la base
        r = (self.exit_range[1] - self.exit_range[0]) / 2

        num_segments = 24
        points = []
        for i in range(num_segments):
            theta = 2 * math.pi * i / num_segments
            x = cx + r * math.cos(theta)
            z = cz + r * math.sin(theta)
            sx, sy, _ = project(Particle(x, y, z, 0, 0, 0, radius=1))
            points.append((sx, sy))

        pygame.draw.polygon(screen, (255, 0, 0), points, 2)  # contorno rojo

class Particle:
    def __init__(self, x, y,z, vx, vy,vz, radius=PARTICLE_RADIUS, color=(0, 200, 255)):
        self.x = x
        self.y = y
        self.z = z
        self.vx = vx
        self.vy = vy
        self.vz = vz
        self.initial_x = x
        self.initial_y = y
        self.initial_z = z
        self.initial_vx = vx
        self.initial_vy = vy
        self.initial_vz = vz
        self.radius = radius
        self.color = color
        self.kinetic_energy=0
        self.potential_energy=0
        self.total_energy= self.potential_energy + self.kinetic_energy
        self.mass = 1
        self.entry_time = pygame.time.get_ticks() / 1000
        self.stopped = False

    def energy(self):
        avg_y = sum(p.y for p in particles)/len(particles)
        self.potential_energy = self.mass * GRAVITY * (HEIGHT - self.y) / max(1, (HEIGHT - avg_y))
#suelo como referencia
        self.kinetic_energy = 0.5 * self.mass * (self.vx**2 + self.vy**2)
    
    def apply_gravity(self, GRAVITY):
        self.vy += GRAVITY
    
    def check_wall_collision(self,container):
        container.check_wall_collision(self)

    def apply_viscosity(self):
        self.vx *= (1 - VISCOUS_COEFF)
        self.vy *= (1 - VISCOUS_COEFF)
        self.vz *= (1- VISCOUS_COEFF)

    def compute_forces(self, neighbors=None):
        # neighbors: lista de partículas cercanas (puede venir del grid)
        fx_total = 0
        fy_total = self.mass * GRAVITY  # gravedad
        fz_total = 0
        # Parámetros    
        k = 0.15      # rigidez
        cx = 0.02    # amortiguamiento
        mu = 0.025    # fricción

        if neighbors:
            for other in neighbors:
                if other is self:
                    continue

                dx = other.x - self.x
                dy = other.y - self.y
                dz = other.z - self.z
                dist = math.sqrt(dx**2 + dy**2 + dz**2)
                
                min_dist = self.radius + other.radius

                if dist < min_dist and dist != 0:
                    nx, ny, nz = dx/dist, dy/dist, dz/dist
                    overlap = min_dist - dist

                    # Fuerza elástica
                    fx_elastic = k * overlap * nx
                    fy_elastic = k * overlap * ny
                    fz_elastic = k * overlap * nz


                    # Amortiguamiento
                    vx_rel = other.vx - self.vx
                    vy_rel = other.vy - self.vy
                    vz_rel = other.vz - self.vz
                    v_rel_n = vx_rel * nx + vy_rel * ny + vz_rel * nz
                    fx_damp = -cx * v_rel_n * nx
                    fy_damp = -cx * v_rel_n * ny
                    fz_damp = -cx * v_rel_n * nz


                    # Fricción tangencial
                    tx, ty, tz = -ny, nx, nz
                    fx_fric = -mu * abs(fx_elastic + fx_damp) * tx
                    fy_fric = -mu * abs(fy_elastic + fy_damp) * ty
                    fz_fric = -mu * abs(fz_elastic + fz_damp) * tz


                    fx_total += fx_elastic + fx_damp + fx_fric
                    fy_total += fy_elastic + fy_damp + fy_fric
                    fz_total += fz_elastic + fz_damp + fz_fric

        # Viscocidad
        fx_total -= VISCOUS_COEFF * self.vx
        fy_total -= VISCOUS_COEFF * self.vy
        fz_total -= VISCOUS_COEFF * self.vz

        return fx_total, fy_total, fz_total


    def check_particle_collision(self, other):
        k = 0.1  # rigidez
        cx = 0.03 # amortiguamiento
        mu = 0.03 # fricción
        dx = other.x - self.x
        dy = other.y - self.y
        dz = other.z - self.z
        dist = math.sqrt(dx**2 + dy**2 + dz**2)
        min_dist = self.radius + other.radius

        if dist < min_dist and dist != 0:
            # vector unitario
            nx = dx / dist
            ny = dy / dist
            nz = dz / dist

            # superposición
            overlap = min_dist - dist

            # --- Fuerza elástica ---
            fx_elastic = k * overlap * nx
            fy_elastic = k * overlap * ny
            fz_elastic = k * overlap * nz

            # --- Amortiguamiento ---
            vx_rel = other.vx - self.vx
            vy_rel = other.vy - self.vy
            vz_rel = other.vz - self.vz

            v_rel_n = vx_rel * nx + vy_rel * ny + vz_rel * nz

            fx_damp = -cx * v_rel_n * nx
            fy_damp = -cx * v_rel_n * ny
            fz_damp = -cx * v_rel_n * nz

            # --- Fricción tangencial ---
            # vector tangente
            tx = -ny
            ty = nx
            tz = nz
            v_rel_t = vx_rel * tx + vy_rel * ty + vz_rel * tz
            fx_fric = -mu * abs(fx_elastic + fx_damp) * tx
            fy_fric = -mu * abs(fy_elastic + fy_damp) * ty
            fz_fric = -mu * abs(fz_elastic + fz_damp) * tz

            # aceleración total
            ax = (fx_elastic + fx_damp + fx_fric) / self.mass
            ay = (fy_elastic + fy_damp + fy_fric) / self.mass
            az = (fz_elastic + fz_damp + fz_fric) / self.mass
            
            dt = 1 / 60  # si controlas FPS a 60
            self.vx += ax * dt
            self.vy += ay * dt
            self.vz += az * dt

            # Para la otra particula (fuerzas opuestas)
            other.vx -= ax * dt
            other.vy -= ay *dt
            other.vz -= az * dt

            # Separación mínima física
            self.x -= nx * overlap/2
            self.y -= ny * overlap/2
            self.z -= nz * overlap/2

            other.x += nx * overlap/2
            other.y += ny * overlap/2
            other.z += nz * overlap/2


    def update(self, neighbors=None, dt=10/60):
        speed = math.sqrt(self.vx**2 + self.vy**2 + self.vz**2)
        if speed < 0.1:
            boost = 0.05 * (0.1 - speed)
            self.vx += random.uniform(-boost, boost)
            self.vy += random.uniform(-boost, boost)
            self.vz += random.uniform(-boost, boost)

        # Calcular fuerzas totales
        fx, fy, fz = self.compute_forces(neighbors)  # tu función de fuerzas actuales

        # Actualizar velocidad
        self.vx += fx / self.mass * dt
        self.vy += fy / self.mass * dt
        self.vz += fz / self.mass * dt


        # Actualizar posición con la nueva velocidad
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.z += self.vz * dt
        
        self.apply_viscosity()
        # Aplicar colisiones
        self.check_wall_collision(container)


    def draw(self, screen):
        sx, sy, size = project(self)
        pygame.draw.circle(screen, self.color, (sx, sy), size)

class Octree:
    def __init__(self, x, y, z, w, h, d, capacity=4, depth=0, max_depth=6):
        self.boundary = (x, y, z, w, h, d)  # cubo delimitante
        self.capacity = capacity
        self.particles = []
        self.divided = False
        self.children = []
        self.depth = depth
        self.max_depth = max_depth

    def subdivide(self):
        x, y, z, w, h, d = self.boundary
        hw, hh, hd = w / 2, h / 2, d / 2
        self.children = [
            Octree(x,       y,       z,       hw, hh, hd, self.capacity, self.depth+1, self.max_depth),
            Octree(x+hw,    y,       z,       hw, hh, hd, self.capacity, self.depth+1, self.max_depth),
            Octree(x,       y+hh,    z,       hw, hh, hd, self.capacity, self.depth+1, self.max_depth),
            Octree(x+hw,    y+hh,    z,       hw, hh, hd, self.capacity, self.depth+1, self.max_depth),
            Octree(x,       y,       z+hd,    hw, hh, hd, self.capacity, self.depth+1, self.max_depth),
            Octree(x+hw,    y,       z+hd,    hw, hh, hd, self.capacity, self.depth+1, self.max_depth),
            Octree(x,       y+hh,    z+hd,    hw, hh, hd, self.capacity, self.depth+1, self.max_depth),
            Octree(x+hw,    y+hh,    z+hd,    hw, hh, hd, self.capacity, self.depth+1, self.max_depth)
        ]
        self.divided = True

    def insert(self, particle):
        x, y, z, w, h, d = self.boundary
        if not (x <= particle.x < x+w and y <= particle.y < y+h and z <= particle.z < z+d):
            return False
        if len(self.particles) < self.capacity or self.depth >= self.max_depth:
            self.particles.append(particle)
            return True
        if not self.divided:
            self.subdivide()
        for child in self.children:
            if child.insert(particle):
                return True
        return False

    def query(self, x, y, z, r, found=None):
        if found is None:
            found = []
        bx, by, bz, bw, bh, bd = self.boundary
        # Verifica si la esfera de radio r intersecta el cubo
        if x + r < bx or x - r > bx + bw or \
           y + r < by or y - r > by + bh or \
           z + r < bz or z - r > bz + bd:
            return found
        # Revisar partículas locales
        for p in self.particles:
            if math.sqrt((p.x - x)**2 + (p.y - y)**2 + (p.z - z)**2) <= r:
                found.append(p)
        # Revisar hijos
        if self.divided:
            for child in self.children:
                child.query(x, y, z, r, found)
        return found


# ----------- CONFIGURACION -------------
container = Container(
    x_min=0, x_max=400, y_min=0, y_max=400, z_min = 0, z_max=200,
    entry_range=(170,200), exit_range=(0, 20)
)

#----------- PROBABILIDAD Y ESTADISTICA
data_log = []
data_log_full = []
regression_data = []
frame_count = 0


def modelos_descriptivos(particles):
    if len(particles) > 0:
        all_x = [p.x for p in particles]
        all_y = [p.y for p in particles]
        all_z = [p.z for p in particles]
        all_vx = [p.vx for p in particles]
        all_vy = [p.vy for p in particles]
        all_vz = [p.vz for p in particles]

        # Positional Statistics
        mean_x = np.mean(all_x)
        mean_y = np.mean(all_y)
        mean_z = np.mean(all_z)

        median_x = np.median(all_x)
        median_y = np.median(all_y)
        median_z = np.median(all_z)

        # Note: Mode is not typically used for continuous data.
        # A simplified approach for mode could involve binning the data.

        # Velocity Statistics
        var_vx = np.var(all_vx)
        std_vx = np.sqrt(var_vx)

        var_vy = np.var(all_vy)
        std_vy = np.sqrt(var_vy)

        var_vz = np.var(all_vz)
        std_vz = np.sqrt(var_vz)


#creamos particula
particles = []

while True:
    if frame_count % 60 == 0:
        # calculo de metricas
        all_x = [p.x for p in particles]
        all_y = [p.y for p in particles]
        all_z = [p.z for p in particles]
        mean_x = np.mean(all_x)
        mean_y = np.mean(all_y)
        mean_z = np.mean(all_z)
        var_vx = np.var([p.vx for p in particles])
        var_vy = np.var([p.vy for p in particles])
        var_vz = np.var([p.vz for p in particles])
        # Recopilar velocidades para los histogramas
        velocities_x = [p.vx for p in particles]
        velocities_y = [p.vy for p in particles]
        velocities_z = [p.vz for p in particles]
        #registro de los datos en segundos
        current_time = pygame.time.get_ticks() / 1000
        data_log.append([current_time, mean_x, mean_y, mean_z, var_vx, var_vy, var_vz])
        data_log_full.append({
        'time': current_time,
        'mean_x': mean_x,
        'var_vx': var_vx,
        'velocities_x': velocities_x,
        'velocities_y': velocities_y,
        'velocities_z': velocities_z
    })
        
    frame_count += 1

    t = pygame.time.get_ticks() / 1000
    vx = 5*math.sin(5*t) + random.uniform(-1,1)
    vy = 1*math.cos(5*t) + random.uniform(-1,1) 
    vz = 3*math.sin(5*t) + random.uniform(-1,1)

    #Manejo de eventos
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            with open('simulacion_fluidos.csv', 'w', newline='') as file:
                writer = csv.writer(file)
                writer.writerow(['Tiempo(s)', 'mean_x', 'mean_y', 'mean_z', 'var_vx', 'var_vy', 'var_vz'])
                writer.writerows(data_log)
            with open('simulacion_data.json', 'w') as f:
                json.dump({
                    'data_log_full': data_log_full,
                    'transit_times': transit_times,
                    'regression_data': regression_data
                }, f)
            pygame.quit()
            sys.exit()

    # generar particulas
    if len(particles) < MAX_PARTICLES:
        x, y, z = container.get_entry_position()
        particles.append(Particle(x, y,z, vx,vy,vz))


    # aplicar gravedad y actualizar particulas
    for p in particles:
        p.apply_gravity(GRAVITY)
        p.update()
        p.check_wall_collision(container)

    # construir octree
    qt = Octree(
        container.x_min, container.y_min, container.z_min,
        container.x_max - container.x_min,
        container.y_max - container.y_min,
        container.z_max - container.z_min
    )

    for p in particles:
        qt.insert(p)

    # verificar colisiones
    for p in particles:
        neighbors = qt.query(p.x, p.y, p.z, PARTICLE_RADIUS*2)
        for n in neighbors:
            if n != p:
                p.check_particle_collision(n)


    # Eliminar particulas que salieron por la salida y registrar el tiempo
    particles_to_remove = [p for p in particles if container.is_in_exit(p)]
    for p in particles_to_remove:
        exit_time = pygame.time.get_ticks() / 1000
        transit_time = exit_time - p.entry_time
        transit_times.append(transit_time)

        # Guarda los datos para la regresión
        regression_data.append({
            'transit_time': transit_time,
            'initial_x': p.initial_x,
            'initial_y': p.initial_y,
            'initial_z': p.initial_z,
            'initial_vx': p.initial_vx,
            'initial_vy': p.initial_vy,
            'initial_vz': p.initial_vz
        })

    particles = [p for p in particles if p not in particles_to_remove]

    # Limpiar pantalla
    screen.fill((0, 0, 0))
    container.draw(screen)
    # Dibujar particula
    for p in particles:
        p.draw(screen)

    # Mostrar la información en la pantalla
    # Cantidad de partículas
    draw_text(f"Partículas: {len(particles)}", 24, 10, 10)

    # Condiciones iniciales
    draw_text("Condiciones iniciales:", 24, 10, 40)
    draw_text(f"  - Gravedad: {GRAVITY}", 20, 20, 65)
    draw_text(f"  - Máx. partículas: {MAX_PARTICLES}", 20, 20, 85)
    draw_text(f"  - Radio: {PARTICLE_RADIUS}", 20, 20, 105)
    draw_text(f"  - Viscosidad: {VISCOUS_COEFF}", 20, 20, 125)
    draw_text(f"  - Restitución: {RESTITUTION}", 20, 20, 145)

    # Frames por segundo
    fps = clock.get_fps()
    draw_text(f"FPS: {fps:.2f}", 24, 10, HEIGHT - 30)


    # Actualizar pantalla
    pygame.display.flip()
    
    #controlar fps
    clock.tick(60)
    keys = pygame.key.get_pressed()
    if keys[pygame.K_w]: cam_y -= 5  # mover arriba
    if keys[pygame.K_s]: cam_y += 5  # mover abajo
    if keys[pygame.K_a]: cam_x -= 5  # mover izquierda
    if keys[pygame.K_d]: cam_x += 5  # mover derecha
    if keys[pygame.K_q]: cam_z += 5  # acercar
    if keys[pygame.K_e]: cam_z -= 5  # alejar
    if keys[pygame.K_UP]: cam_rot_x += 0.02
    if keys[pygame.K_DOWN]: cam_rot_x -= 0.02
    if keys[pygame.K_LEFT]: cam_rot_y += 0.02
    if keys[pygame.K_RIGHT]: cam_rot_y -= 0.02
    modelos_descriptivos(particles)

