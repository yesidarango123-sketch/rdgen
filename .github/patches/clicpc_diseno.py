#!/usr/bin/env python3
"""Diseno propio de ClicPC sobre las pantallas del programa. Se corre en la raiz del codigo ya descargado,
despues de los demas parches. Cada cambio exige encontrar su texto exacto: si no, la compilacion falla."""
import sys

RAIZ = sys.argv[1] if len(sys.argv) > 1 else '.'
PAGINAS = RAIZ + '/flutter/lib/desktop/pages/'


class Archivo:
    def __init__(self, ruta):
        self.ruta = ruta
        with open(ruta, encoding='utf-8', newline='') as f:
            texto = f.read()
        self.crlf = '\r\n' in texto
        self.t = texto.replace('\r\n', '\n')

    def cambiar(self, viejo, nuevo, veces=1):
        hay = self.t.count(viejo)
        if hay == 0 or (veces and hay != veces):
            sys.exit(f'ClicPC: en {self.ruta} se esperaba {veces or "al menos 1"} y hay {hay}: {viejo[:70]!r}')
        self.t = self.t.replace(viejo, nuevo)

    def guardar(self):
        with open(self.ruta, 'w', encoding='utf-8', newline='') as f:
            f.write(self.t.replace('\n', '\r\n') if self.crlf else self.t)


# ---------- Colores: azul noche, azul y verde de la marca ----------
c = Archivo(RAIZ + '/flutter/lib/common.dart')
for viejo, nuevo in [('0xFF0071FF', '0xFF1E8BFF'), ('0x770071FF', '0x771E8BFF'), ('0xAA0071FF', '0xAA1E8BFF'),
                     ('0xFF2C8CFF', '0xFF1E8BFF'), ('0xFFEFEFF2', '0xFFEAF1FD'), ('0xFF18191E', '0xFF050C1F'),
                     ('0xFF24252B', '0xFF0B1736'), ('primary: Colors.blue,', 'primary: Color(0xFF1E8BFF),'),
                     ('hoverColor: Color.fromARGB(255, 45, 46, 53),', 'hoverColor: Color(0xFF12264F),'),
                     ('highlight: Color(0xFF3F3F3F),', 'highlight: Color(0xFF12264F),'),
                     ('border: Color(0xFF555555),', 'border: Color(0xFF1D3A72),')]:
    c.cambiar(viejo, nuevo, veces=0)
c.guardar()

# ---------- Pantalla principal: credencial arriba y conexion abajo (antes: dos columnas) ----------
h = Archivo(PAGINAS + 'desktop_home_page.dart')
h.cambiar(r'''    super.build(context);
    final isIncomingOnly = bind.isIncomingOnly();
    return _buildBlock(
        child: Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        buildLeftPane(context),
        if (!isIncomingOnly) const VerticalDivider(width: 1),
        if (!isIncomingOnly) Expanded(child: buildRightPane(context)),
      ],
    ));
  }
''', r'''    super.build(context);
    // Los equipos que solo reciben soporte conservan la ventana compacta.
    if (bind.isIncomingOnly()) {
      return _buildBlock(
          child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [buildLeftPane(context)],
      ));
    }
    return _buildBlock(
      child: ChangeNotifierProvider.value(
        value: gFFI.serverModel,
        child: Container(
          color: Theme.of(context).scaffoldBackgroundColor,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              clicpcCabecera(context),
              if (!bind.isOutgoingOnly())
                Center(child: buildPresetPasswordWarning()),
              ConstrainedBox(
                constraints: const BoxConstraints(maxHeight: 180),
                child: SingleChildScrollView(
                  child: Obx(() => buildHelpCards(stateGlobal.updateUrl.value)),
                ),
              ),
              Expanded(child: buildRightPane(context)),
            ],
          ),
        ),
      ),
    );
  }

  Widget clicpcCabecera(BuildContext context) {
    final saliente = bind.isOutgoingOnly();
    final texto = Theme.of(context).textTheme.titleLarge?.color;
    return Container(
      margin: const EdgeInsets.fromLTRB(16, 14, 16, 0),
      padding: const EdgeInsets.all(1.5),
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(18),
        gradient: const LinearGradient(
            colors: [Color(0xFF1E8BFF), Color(0xFF19EC6A)]),
      ),
      child: Container(
        padding: const EdgeInsets.fromLTRB(14, 8, 10, 14),
        decoration: BoxDecoration(
          color: Theme.of(context).colorScheme.background,
          borderRadius: BorderRadius.circular(16.5),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                loadLogo(),
                Expanded(
                  child: Text(
                    translate(saliente ? "outgoing_only_desk_tip" : "desk_tip"),
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                    style: TextStyle(
                        fontSize: 12,
                        height: 1.35,
                        color: texto?.withOpacity(0.65)),
                  ).marginOnly(left: 14, right: 8),
                ),
                if (!bind.isDisableSettings()) buildPopupMenu(context),
              ],
            ),
            if (!saliente)
              Consumer<ServerModel>(builder: (context, model, child) {
                final unaVez = model.approveMode != 'click' &&
                    model.verificationMethod != kUsePermanentPassword;
                void copiar(String valor) {
                  Clipboard.setData(ClipboardData(text: valor));
                  showToast(translate("Copied"));
                }

                return Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Expanded(
                      child: clicpcDato(context, "ID", model.serverId, 28, [
                        clicpcBoton(Icons.copy_rounded, "Copy",
                            () => copiar(model.serverId.text)),
                      ]),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: clicpcDato(context, "One-time Password",
                          model.serverPasswd, 20, [
                        if (unaVez)
                          clicpcBoton(Icons.copy_rounded, "Copy",
                              () => copiar(model.serverPasswd.text)),
                        if (unaVez)
                          clicpcBoton(Icons.refresh, "Refresh Password",
                              () => bind.mainUpdateTemporaryPassword()),
                        if (!bind.isDisableSettings())
                          clicpcBoton(
                              Icons.edit,
                              "Change Password",
                              () => DesktopSettingPage.switch2page(
                                  SettingsTabKey.safety)),
                      ]),
                    ),
                  ],
                ).marginOnly(top: 10);
              }),
          ],
        ),
      ),
    );
  }

  Widget clicpcDato(BuildContext context, String titulo,
      TextEditingController control, double tamano, List<Widget> botones) {
    return Container(
      padding: const EdgeInsets.fromLTRB(12, 8, 4, 4),
      decoration: BoxDecoration(
        color: Theme.of(context).scaffoldBackgroundColor,
        borderRadius: BorderRadius.circular(12),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            translate(titulo),
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: TextStyle(
                fontSize: 12,
                color: Theme.of(context)
                    .textTheme
                    .titleLarge
                    ?.color
                    ?.withOpacity(0.6)),
          ),
          SizedBox(
            height: 44,
            child: Row(
              children: [
                Expanded(
                  child: TextFormField(
                    controller: control,
                    readOnly: true,
                    style: TextStyle(
                        fontSize: tamano, fontWeight: FontWeight.w600),
                    decoration: const InputDecoration(
                      border: InputBorder.none,
                      filled: false,
                      isDense: true,
                      contentPadding: EdgeInsets.symmetric(vertical: 6),
                    ),
                  ).workaroundFreezeLinuxMint(),
                ),
                ...botones,
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget clicpcBoton(IconData icono, String ayuda, VoidCallback alPulsar) {
    return IconButton(
      tooltip: translate(ayuda),
      icon: Icon(icono, size: 19),
      color: MyTheme.accent,
      splashRadius: 18,
      padding: EdgeInsets.zero,
      constraints: const BoxConstraints(minWidth: 32, minHeight: 32),
      onPressed: alPulsar,
    );
  }
''')

# Los avisos (instalar, permisos, actualizar) pasan a franja horizontal; en la ventana compacta quedan como antes.
h.cambiar(r'''    return Stack(
      children: [
        Container(
          margin: EdgeInsets.fromLTRB(
              0, marginTop, 0, bind.isIncomingOnly() ? marginTop : 0),''', r'''    if (!bind.isIncomingOnly()) {
      return Container(
        margin: const EdgeInsets.fromLTRB(16, 10, 16, 0),
        padding: const EdgeInsets.fromLTRB(16, 10, 10, 10),
        decoration: BoxDecoration(
          borderRadius: BorderRadius.circular(14),
          gradient: const LinearGradient(
              colors: [Color(0xFF10489A), Color(0xFF0B6B47)]),
        ),
        child: Row(
          children: [
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  if (title.isNotEmpty)
                    Text(translate(title),
                        style: const TextStyle(
                            color: Colors.white,
                            fontWeight: FontWeight.bold,
                            fontSize: 14)),
                  if (content.isNotEmpty)
                    Text(translate(content),
                        style: const TextStyle(
                            color: Colors.white, height: 1.4, fontSize: 12.5)),
                  if (help != null)
                    InkWell(
                      onTap: () async => await launchUrl(Uri.parse(link!)),
                      child: Text(translate(help),
                          style: const TextStyle(
                              decoration: TextDecoration.underline,
                              color: Colors.white,
                              fontSize: 12)),
                    ),
                ],
              ),
            ),
            if (btnText.isNotEmpty)
              FixedWidthButton(
                width: 130,
                padding: 8,
                isOutline: true,
                text: translate(btnText),
                textColor: Colors.white,
                borderColor: Colors.white,
                textSize: 14,
                radius: 10,
                onTap: onPressed,
              ).marginOnly(left: 12),
            if (closeButton == true)
              IconButton(
                icon: const Icon(Icons.close, color: Colors.white, size: 18),
                onPressed: closeCard,
              ),
          ],
        ),
      );
    }

    return Stack(
      children: [
        Container(
          margin: EdgeInsets.fromLTRB(
              0, marginTop, 0, bind.isIncomingOnly() ? marginTop : 0),''')
h.guardar()

# ---------- Conectar: barra a todo lo ancho (antes: tarjeta angosta centrada a la izquierda) ----------
p = Archivo(PAGINAS + 'connection_page.dart')
p.cambiar(r''').marginOnly(top: 22),
            SizedBox(height: 12),
            Divider().paddingOnly(right: 12),
''', r''').marginOnly(top: 12, right: 16),
            SizedBox(height: 6),
''')
p.cambiar(').paddingOnly(left: 12.0)),', ').paddingOnly(left: 16.0)),')
p.cambiar(r'''      width: 320 + 20 * 2,
      padding: const EdgeInsets.fromLTRB(20, 24, 20, 22),''', r'''      padding: const EdgeInsets.fromLTRB(14, 10, 14, 14),''')
p.cambiar('border: Border.all(color: Theme.of(context).colorScheme.background)),',
          'color: Theme.of(context).colorScheme.background,\n'
          '          border: Border.all(color: MyTheme.color(context).border ?? MyTheme.border)),')
p.cambiar('getConnectionPageTitle(context, false).marginOnly(bottom: 15),',
          'getConnectionPageTitle(context, false).marginOnly(bottom: 8),')
p.cambiar(r'''                )),
              ],
            ),
            Padding(
              padding: const EdgeInsets.only(top: 13.0),
              child: Row(mainAxisAlignment: MainAxisAlignment.end, children: [
''', r'''                )),
                const SizedBox(width: 10),
''')
p.cambiar(r'''              ]),
            ),
          ],
        ),
      ),
    );
    return Container(
        constraints: const BoxConstraints(maxWidth: 600), child: w);''', r'''              ],
            ),
          ],
        ),
      ),
    );
    return w;''')
p.cambiar('horizontal: 15, vertical: 13)),', 'horizontal: 15, vertical: 9)),')
p.cambiar('height: 28.0,\n                  child: ElevatedButton(', 'height: 46.0,\n                  child: ElevatedButton(')
p.cambiar('height: 28.0,\n                  width: 28.0,', 'height: 46.0,\n                  width: 46.0,')
p.guardar()
print('ClicPC: diseno aplicado')
