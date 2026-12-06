from django.contrib import admin
from .models import (TemplateSite, SitePage, SiteSection, HeaderConfig,
                     FooterConfig, DesignSystem, MediaItem, VersionPage)

admin.site.register([TemplateSite, SitePage, SiteSection, HeaderConfig,
                     FooterConfig, DesignSystem, MediaItem, VersionPage])
