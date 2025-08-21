import pandas as pd
import matplotlib.pyplot as plt
import json
import numpy as np
from sklearn.linear_model import LinearRegression
import statsmodels.api as sm 

try:
    # Carga los datos desde el archivo CSV
    df = pd.read_csv('simulacion_fluidos.csv')

    # Crea el gráfico
    plt.figure(figsize=(12, 8))

    # Grafica la posición media y la varianza de la velocidad
    plt.plot(df['Tiempo(s)'], df['mean_x'], label='Posición Media X', linestyle='-')
    plt.plot(df['Tiempo(s)'], df['mean_y'], label='Posición Media Y', linestyle='-')
    plt.plot(df['Tiempo(s)'], df['mean_z'], label='Posición Media Z', linestyle='-')
    plt.plot(df['Tiempo(s)'], df['var_vx'], label='Varianza Velocidad X', linestyle='--')
    plt.plot(df['Tiempo(s)'], df['var_vy'], label='Varianza Velocidad Y', linestyle='--')
    plt.plot(df['Tiempo(s)'], df['var_vz'], label='Varianza Velocidad Z', linestyle='--')

    plt.title('Tendencia de la Posición y la Velocidad')
    plt.xlabel('Tiempo (s)')
    plt.ylabel('Valor')
    plt.legend()
    plt.grid(True)
    plt.show()

except FileNotFoundError:
    print("Error: El archivo 'simulacion_fluidos.csv' no se encuentra.")
    print("Asegúrate de ejecutar la simulación y cerrar la ventana para generar el archivo.")
except Exception as e:
    print(f"Ocurrió un error: {e}")


try:
    with open('simulacion_data.json', 'r') as f:
        data = json.load(f)
    
    # 1. Gráficos de tendencias (Posición Media y Varianza de Velocidad)
    df = pd.DataFrame(data['data_log_full'])
    
    # 2. Histogramas de velocidades
    velocities_x = np.array([v for sublist in df['velocities_x'] for v in sublist])
    velocities_y = np.array([v for sublist in df['velocities_y'] for v in sublist])
    velocities_z = np.array([v for sublist in df['velocities_z'] for v in sublist])
    
    fig, axs = plt.subplots(1, 3, figsize=(18, 6))
    fig.suptitle('Distribución de Velocidades')
    
    axs[0].hist(velocities_x, bins=50, color='skyblue', edgecolor='black')
    axs[0].set_title('Velocidad en el Eje X')
    axs[0].set_xlabel('Velocidad')
    axs[0].set_ylabel('Frecuencia')
    
    axs[1].hist(velocities_y, bins=50, color='lightgreen', edgecolor='black')
    axs[1].set_title('Velocidad en el Eje Y')
    axs[1].set_xlabel('Velocidad')
    axs[1].set_ylabel('Frecuencia')
    
    axs[2].hist(velocities_z, bins=50, color='salmon', edgecolor='black')
    axs[2].set_title('Velocidad en el Eje Z')
    axs[2].set_xlabel('Velocidad')
    axs[2].set_ylabel('Frecuencia')
    
    plt.tight_layout()
    plt.show()

    # 3. Histograma de Tiempos de Tránsito
    transit_times = data['transit_times']
    
    plt.figure(figsize=(10, 6))
    plt.hist(transit_times, bins=30, color='purple', edgecolor='black')
    plt.title('Distribución de Tiempos de Tránsito')
    plt.xlabel('Tiempo de Tránsito (s)')
    plt.ylabel('Frecuencia')
    plt.show()

     # Sección para el análisis de regresión y correlación
    print("\n--- Análisis de Regresión Lineal Múltiple ---")

    # Cargar los datos de regresión en un DataFrame
    df_reg = pd.DataFrame(data['regression_data'])

    if not df_reg.empty:
        # 1. Análisis de Correlación
        print("\nMatriz de correlación:")
        print(df_reg.corr())

        # 2. Regresión Lineal Múltiple
        # Variables independientes (X) y dependiente (y)
        X = df_reg[['initial_x', 'initial_y', 'initial_z', 'initial_vx', 'initial_vy', 'initial_vz']]
        y = df_reg['transit_time']

        # Añadir una constante (intercepto) al modelo
        X = sm.add_constant(X) 

        # Crear y ajustar el modelo
        model = sm.OLS(y, X).fit()

        # Mostrar el resumen estadístico completo
        print("\nResumen del modelo de Regresión:")
        print(model.summary())

        # Opcional: Graficar los residuos para verificar la normalidad
        residuals = model.resid
        plt.figure(figsize=(8, 6))
        plt.scatter(model.predict(X), residuals)
        plt.title('Gráfico de Residuos')
        plt.xlabel('Valores Predichos')
        plt.ylabel('Residuos')
        plt.axhline(y=0, color='r', linestyle='--')
        plt.show()

    
except FileNotFoundError:
    print("Error: El archivo 'simulacion_data.json' no se encuentra.")
    print("Asegúrate de ejecutar la simulación y cerrar la ventana para generar el archivo.")