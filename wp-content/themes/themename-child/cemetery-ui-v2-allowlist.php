<?php
/**
 * UI v2 rollout allowlist for /cemeteries/<slug>/ pages.
 * Extend this array gradually during soft rollout.
 */
return [
    // Required core checks (akulovskoe restored from backup = excluded from UI v2).
    'ivanovskoe-kladbishhe',
    'khovanskoe-kladbishhe-zapadnoe',

    // Additional base pages.
    'alabushevskoe-kladbishhe-5',
    'alekseevskoe-kladbishhe',
    'altufevskoe-kladbishhe',

    // Override-wp style pages.
    'centralnoe-gorodskoe-kladbishhe-ramenskogo-gorodskogo-okruga-kladbishhe',
    'khovrino-kladbishhe',
    'stolichnoe-kladbishhe-domashnikh-zhivotnykh-kladbishhe',
    'peselencheskoe-kladbishhe-derevni-grebnevo-kladbishhe',
];

