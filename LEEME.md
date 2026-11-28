# SA DE Pak Updater

**Convierte mods `.pak` antiguos de GTA San Andreas – The Definitive Edition para que funcionen en la versión 1.112** (el parche de noviembre de 2024).

*English version: [README.md](README.md).*

---

## Qué arregla

Desde el parche 1.112, casi todos los mods de vehículos publicados antes hacen que el juego se cierre en cuanto carga el coche, con errores como:

```
LowLevelFatalError [File:Unknown] [Line: 3320]
SkeletalMesh /Game/SanAndreas/Vehicles/SKR_cabbie.SKR_cabbie: Serial size mismatch: Got 1683136, Expected 1683134
```

o

```
Serialization Error : Action Needed
Corrupt data found, please verify your installation.
```

Y si el coche llega a cargar, a veces **las ventanas salen con cuadros grises**.

## Por qué pasa

1. **Buffer de adyacencia.** Los modelos exportados antes del parche guardan en cada LOD un buffer de índices de adyacencia (se usaba para teselación). El juego actualizado ya no lo lee, así que al cargar el modelo se desalinea y falla. Los coches del propio juego y los mods hechos para la 1.112 no lo llevan.
2. **Materiales renombrados.** El parche renombró los materiales de cristal y movió algunos comunes. Si un mod pide uno que ya no existe, el juego dibuja la textura por defecto (cuadros grises):

   | Material antiguo | Material en la 1.112 |
   |---|---|
   | `MI_vehiclegeneric256_FFFFFFxx` (cristal) | `MI_Vehicle_Glass_SA_VGD` |
   | `MI_vehicleshatter128…` (cristal roto) | `MI_Vehicle_Glass_Shatter_SA_VGD` |
   | `/Game/Common/MI_…` | `/Game/Common/Materials/MI_…` |

La aplicación quita el buffer de adyacencia, ajusta los tamaños internos del paquete, redirige los materiales que faltan y vuelve a empaquetar el `.pak`. Los demás archivos del mod (texturas, etc.) se copian tal cual, con su compresión original.

## Capturas

| Antes: el juego se cierra al cargar el coche | Antes: ventanas con cuadros grises |
|---|---|
| ![Cierre al cargar un mod de vehículo antiguo](docs/screenshots/before-crash.png) | ![Mod antiguo con las ventanas en cuadros grises](docs/screenshots/before-windows.jpg) |

**Después de convertirlos:** los mismos mods cargan y las ventanas se ven bien.

![Mod convertido funcionando en el juego](docs/screenshots/after-phoenix.jpg)

| Antes | Después |
|---|---|
| ![Mod del Lamborghini (Bullet) con las ventanas en cuadros grises](docs/screenshots/before-bullet.jpg) | ![Mod del Lamborghini (Bullet) después de convertirlo](docs/screenshots/after-bullet.jpg) |

**La aplicación:**

![Ventana de SA DE Pak Updater](docs/screenshots/app.png)

## Descarga

Descarga `SADE-Pak-Updater-x.y.z-win64.zip` desde la página de **Releases**, descomprímelo donde quieras y abre `SADE-Pak-Updater.exe`. No hay que instalar nada más.

> **SmartScreen / antivirus:** el `.exe` no está firmado digitalmente, así que Windows puede mostrar "Windows protegió su PC" (pulsa **Más información → Ejecutar de todas formas**), y algún antivirus puede marcar por error los ejecutables hechos con PyInstaller. Todo el código fuente está en este repositorio y cada `.exe` publicado lo compila GitHub Actions automáticamente a partir de él.

## Cómo se usa

1. Abre `SADE-Pak-Updater.exe`.
2. **Carpeta de salida:** la recomendada es la carpeta `~mods` del juego:
   `…\GTA San Andreas - Definitive Edition\Gameface\Content\Paks\~mods`
   La app intenta encontrarla sola (botón **Usar ~mods del juego**). Con `~mods` como salida, los mods convertidos quedan instalados directamente, y además se comprueba si faltan materiales y si hay mods que sustituyen el mismo coche.
3. **Arrastra uno o varios `.pak`** a la ventana (o haz clic en el recuadro para elegirlos). Se convierten en el momento.

También puedes arrastrar los `.pak` sobre el icono del `.exe`. El idioma (Español / English) se cambia arriba a la derecha.

- Los archivos originales nunca se modifican. Si conviertes un pak que ya está en la carpeta de salida (por ejemplo, uno que ya tienes en `~mods`), antes se guarda el original en `SADE-Pak-Updater backup`, junto a la carpeta `Gameface` (fuera de `Paks`, para que el juego no lo cargue).
- Los convertidos conservan el nombre original. Es importante: los paks que terminan en `_P` necesitan ese sufijo para tener prioridad.
- Los paks que no necesitan cambios (mods solo de texturas, mods ya hechos para la 1.112) se copian tal cual a la carpeta de salida.

### Línea de comandos

```
python -m sade_pak_updater mod1.pak mod2.pak -o "…\Gameface\Content\Paks\~mods"
python -m sade_pak_updater carpeta_de_mods -o salida --dry-run --lang es
```

`--dry-run` solo analiza y dice qué cambiaría.

## Limitaciones

- Pensada para mods de **vehículos** (SkeletalMesh). Si un modelo usa algo que no reconoce (física de tela, perfiles de pesos, LOD en streaming…), no se escribe nada para ese pak y se indica el motivo.
- Si un mod pide un material que no existe ni en el juego ni en el propio mod, y no hay equivalente conocido, la app lo avisa; esa parte se verá con cuadros grises. Esta comprobación solo se hace cuando la carpeta de salida está dentro del juego.
- Algunos mods incluyen archivos de datos (`handling.cfg`, `carcols.dat`, `vehicles.ide`…) de una versión anterior. Sustituyen al archivo completo del juego y pueden deshacer cambios del parche. La app lo avisa pero no los toca.
- El modelo convertido se guarda sin comprimir, así que el `.pak` puede ocupar algo más que el original.
- Solo paks de versión 3 sin cifrar (el formato de todos los mods de la Definitive Edition).

## Requisitos

- El `.exe` no necesita nada más.
- Para ejecutar el código fuente: Python 3.8 o superior. Doble clic en `SADE-Pak-Updater.pyw`. Arrastrar y soltar funciona mejor con `pip install tkinterdnd2` (el `.exe` ya lo incluye); sin él se usa un método alternativo de Windows.
- Si la app se cierra de golpe, el motivo queda escrito en `.sade_pak_updater_crash.log`, en tu carpeta de usuario.

### Compilar el `.exe`

En Windows, con Python instalado, ejecuta `build_exe.bat`. El ejecutable queda en `dist\SADE-Pak-Updater.exe`.

Las versiones se compilan solas: al subir una etiqueta como `v1.1.1`, GitHub Actions compila el `.exe` en Windows y adjunta el zip a la release.

## Sobre los mods convertidos

Esta herramienta no incluye ningún archivo del juego ni de ningún mod. Los mods convertidos siguen siendo obra de sus autores: úsalos para ti y **pide permiso al autor original antes de volver a publicarlos**.

## Licencia

MIT. Ver [LICENSE](LICENSE).
