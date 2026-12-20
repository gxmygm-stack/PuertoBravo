# Bibliotecas de terceros que van en el repositorio

Binarios que no se pueden instalar con pip tal cual y que los programas o `compilar.bat` usan. Las huellas SHA-256 sirven
para comprobar que el archivo es el que se puso aquí: en PowerShell, `Get-FileHash <archivo>`.

## openal_soft/soft_oal.dll

- Qué es: OpenAL Soft 1.25.2, la biblioteca del sonido envolvente (`juego/audio_al.py`), compilada para Windows de 64 bits.
- De dónde sale: la versión para Windows de 64 bits publicada por el proyecto OpenAL Soft, https://openal-soft.org/.
- Licencia: GNU LGPL 2, en `openal_soft/LICENCIA_OpenAL_Soft.txt`. Se usa como biblioteca dinámica, sin cambios: se puede sustituir por otra versión.
- SHA-256: `3963b06e319180700be0bcc0d027336664bb3a4975876b4a5442f10746fab5b4`
- Tamaño: 3834368 bytes.

## numpy_antiguo/numpy-2.5.4-cp315-cp315-win_amd64.whl

- Qué es: numpy 2.5.4 para Python 3.15, compilado sin instrucciones mínimas del procesador (`cpu-baseline=none`), para que el juego funcione en equipos antiguos; las instrucciones rápidas se eligen al vuelo si el procesador las tiene.
- De dónde sale: compilado aquí desde el código de numpy 2.5.4 con `herramientas/compilar_numpy_antiguo.bat`; `herramientas/poner_numpy_antiguo.py` lo coloca en la compilación.
- Licencia: BSD de tres cláusulas, la de numpy (va dentro de la rueda).
- SHA-256: `18e3e8ae808e5c8f05e7ef61a3d5d3236e9c90e14ca0fb7f797f95146ec295a7`
- Tamaño: 6621278 bytes.

## tolk/x64

- Qué es: Tolk 2.0 (revisión `add14ac4bcf6d13867c645b6535f14f65f39c3f2`), la biblioteca que detecta el lector de pantalla
  activo y habla y escribe braille a través de él. Incluye `Tolk.dll`, los módulos de cliente de los lectores para Windows
  de 64 bits y sus archivos de configuración, copiados sin cambios del paquete oficial `tolk.zip` de la publicación
  `release-build` (https://github.com/boz700908/tolk/releases/tag/release-build). No se copian `Tolk.lib`, `Tolk.exp` ni
  `TolkGml.dll`, que son de compilación o del motor GameMaker y no se usan. `juego/lector_tolk.py` los busca aquí desde el
  código fuente y en `lib/tolk/` en la versión compilada (`compilar.bat` los copia).
- De dónde sale: https://github.com/boz700908/tolk, publicación `release-build`. SHA-256 de `tolk.zip`:
  `2a1c3928be8568d68f848a41cd12eb13f63f69cb22e9131050903fbf975f1e20`.
- Licencia: GNU LGPL 3, en `tolk/LICENCIA_Tolk.txt`; el módulo cliente de NVDA lleva GNU LGPL 2.1, en
  `tolk/LICENCIA_Tolk_NVDA.txt`.
- Archivos y SHA-256:

  | Archivo | Bytes | SHA-256 |
  |---|---|---|
  | `x64/Tolk.dll` | 195584 | `b7ba589a33a4ea7ac5f465046d37c4f2f02d686b269120363cfdb214eaefa1dd` |
  | `x64/byctrl-x64.dll` | 412320 | `d04567b3c83165de106fcdab34096282ecea4fd9896bc741eb765e5a14895e86` |
  | `x64/byctrl.conf` | 921 | `5bbdbc946038965f6b86dde39519378350ff84c833d2ce6541196d8c42e199b8` |
  | `x64/dolapi32.dll` | 148216 | `9bbf8a52f08e9ee0b0d2f8a7165eba51388207a95e3ab0e9189c21858a238452` |
  | `x64/ibmeci.dll` | 311296 | `e06d9103ed50f3fbc3db67c3a882e3e165584d3c1793120d426421c5ab46e376` |
  | `x64/nvdaControllerClient64.dll` | 263832 | `8734fe8274aa527ff5e409f5e6bc8df1a8d39c06bf5a472627abd97663ee721a` |
  | `x64/PCTKUSR.dll` | 107992 | `4d3d96f9eb7dab8c25932e1a680c209a983110a145c65da27ff5a13621a82d67` |
  | `x64/SAAPI64.dll` | 85984 | `5e7256de486fa91f5fd7d3d3650e7f6e60b75b6a60b09525ad8cac0d4bce29ab` |
  | `x64/TTSHelper.dll` | 577616 | `fdf8a0e67f2e07af915de3fff22351967c8d257fe3be6653e06973e31e55380f` |
  | `x64/TTSHelperIFly.dll` | 812176 | `93eab9a13411ba36ebac778de2b566afcaa2f144f87a27978c28a1ccec44e934` |
  | `x64/ZDCloudAPI.dll` | 125216 | `f33152b4331cf5f49fa70a21129971e872be77ef5edd3b42ca28771364528401` |
  | `x64/ZDSRAPI_x64.dll` | 404624 | `b71c5eb1a81f24ef98c21bafe770eab33f75256f3676b9c3a01c99341c1413c3` |
  | `x64/ZDSRAPI.ini` | 414 | `417df6d17785af2a6d0f5d83814d02f830dfd0ddad7ecb89368120202a5dbfab` |
