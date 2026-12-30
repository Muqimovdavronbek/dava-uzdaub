import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../../../ui/core/theme.dart';
import '../view_models/studio_view_model.dart';

class SettingsScreen extends StatefulWidget {
  const SettingsScreen({super.key, required this.viewModel});

  final StudioViewModel viewModel;

  @override
  State<SettingsScreen> createState() => _SettingsScreenState();
}

class _SettingsScreenState extends State<SettingsScreen> {
  late final TextEditingController _urlCtrl;

  @override
  void initState() {
    super.initState();
    _urlCtrl = TextEditingController(text: widget.viewModel.serverUrl);
  }

  @override
  void dispose() {
    _urlCtrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: widget.viewModel,
      builder: (context, _) {
        final vm = widget.viewModel;
        return ListView(
          padding: const EdgeInsets.all(16),
          children: [
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text(
                      'Dava Uzdaub Server Manzili',
                      style: TextStyle(fontWeight: FontWeight.w700, fontSize: 15),
                    ),
                    const SizedBox(height: 6),
                    const Text(
                      'Uyda bir xil Wi-Fi orqali kompyuter IP manzilini (masalan: http://192.168.1.5:8000) yoki VPS server domeningizni kiriting.',
                      style: TextStyle(fontSize: 12, color: Colors.white60),
                    ),
                    const SizedBox(height: 12),
                    TextField(
                      controller: _urlCtrl,
                      keyboardType: TextInputType.url,
                      decoration: const InputDecoration(
                        labelText: 'Backend API URL',
                        hintText: 'http://192.168.1.100:8000',
                      ),
                    ),
                    const SizedBox(height: 12),
                    Row(
                      children: [
                        Expanded(
                          child: FilledButton.icon(
                            onPressed: () async {
                              await vm.setServerUrl(_urlCtrl.text);
                              if (context.mounted) {
                                ScaffoldMessenger.of(context).showSnackBar(
                                  SnackBar(
                                    content: Text(
                                      vm.isConnected
                                          ? 'Serverga muvaffaqiyatli ulandi!'
                                          : 'Saqlandi, lekin server hozircha javob bermadi',
                                    ),
                                  ),
                                );
                              }
                            },
                            icon: const Icon(Icons.save_rounded),
                            label: const Text('Saqlash va Tekshirish'),
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 12),
            Card(
              child: ListTile(
                leading: const Icon(Icons.language_rounded, color: UzDubTheme.skyAccent),
                title: const Text('Web Platformani Brauzerda Ochish'),
                subtitle: Text(vm.serverUrl.replaceAll(':8000', ':3000')),
                trailing: const Icon(Icons.open_in_new_rounded, size: 18),
                onTap: () {
                  final webUrl = vm.serverUrl.replaceAll(':8000', ':3000');
                  launchUrl(Uri.parse(webUrl), mode: LaunchMode.externalApplication);
                },
              ),
            ),
            const SizedBox(height: 14),
            const Text(
              'O‘zbekcha Studiya Ovozlari (6 ta 0-Kalit Profil)',
              style: TextStyle(fontWeight: FontWeight.w700, fontSize: 15),
            ),
            const SizedBox(height: 8),
            ...vm.voices.map(
              (v) => Card(
                margin: const EdgeInsets.only(bottom: 8),
                child: ListTile(
                  leading: CircleAvatar(
                    backgroundColor: UzDubTheme.cinemaGold.withValues(alpha: 0.16),
                    child: Icon(
                      v.gender == 'female' ? Icons.face_3_rounded : Icons.face_rounded,
                      color: UzDubTheme.cinemaGold,
                    ),
                  ),
                  title: Text(v.name, style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 14)),
                  subtitle: Text(v.description, style: const TextStyle(fontSize: 12, color: Colors.white60)),
                ),
              ),
            ),
          ],
        );
      },
    );
  }
}
