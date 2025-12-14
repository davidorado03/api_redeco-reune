"""
Módulo de vistas organizadas por funcionalidad.
"""
# Import auth views
from .auth_views import (
    index,
    login_view,
    logout_view,
)

# Import catalog views
from .catalog_views import (
    catalogs_medios,
    catalogs_niveles_atencion,
    catalogs_estados,
    catalogs_codigos_postales,
    catalogs_municipios,
    catalogs_colonias,
    catalogs_productos,
    catalogs_causas,
)

# Import REUNE views
from .reune_views import (
    reune_consultas,
    reune_consultar_folios,
    reune_eliminar_folio,
)

# Import clientes views
from .clientes_views import (
    clientes_list,
    clientes_create,
    clientes_edit,
    clientes_delete,
)

# Import quejas views
from .quejas_views import (
    quejas_list,
    queja_detail,
    quejas_delete,
    quejas_batch_send,
    queja_send_individual,
)

# Import create queja view
from .create_queja_view import (
    create_queja,
)

# Import envios views
from .envios_views import (
    envios_list,
    envio_detail,
)

__all__ = [
    # Auth
    'index',
    'login_view',
    'logout_view',
    # Catalogs
    'catalogs_medios',
    'catalogs_niveles_atencion',
    'catalogs_estados',
    'catalogs_codigos_postales',
    'catalogs_municipios',
    'catalogs_colonias',
    'catalogs_productos',
    'catalogs_causas',
    # REUNE
    'reune_consultas',
    'reune_consultar_folios',
    'reune_eliminar_folio',
    # Clientes
    'clientes_list',
    'clientes_create',
    'clientes_edit',
    'clientes_delete',
    # Quejas
    'quejas_list',
    'queja_detail',
    'quejas_delete',
    'quejas_batch_send',
    'queja_send_individual',
    'create_queja',
    # Envíos
    'envios_list',
    'envio_detail',
]
