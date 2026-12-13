"""Seed infrastructure catalog for testing."""
from django.core.management.base import BaseCommand
from game.models import CountryInfrastructure
from game.infra_catalog import INFRASTRUCTURE_CATALOG


class Command(BaseCommand):
    help = 'Show infrastructure catalog'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Infrastructure Catalog:'))
        self.stdout.write('=' * 60)

        economic = {k: v for k, v in INFRASTRUCTURE_CATALOG.items() if v['category'] == 'economic'}
        welfare = {k: v for k, v in INFRASTRUCTURE_CATALOG.items() if v['category'] == 'welfare'}

        self.stdout.write(self.style.WARNING('\n📊 ECONOMIC INFRASTRUCTURE:'))
        for key, item in economic.items():
            self.stdout.write(f"  {item['icon']} {item['name_en']} ({item['name_fa']})")
            self.stdout.write(f"     Cost: ${item['cost']:,} | Daily Income: ${item['daily_income']:,} | Approval: +{item['approval_bonus']}%")

        self.stdout.write(self.style.WARNING('\n🏘️ WELFARE INFRASTRUCTURE:'))
        for key, item in welfare.items():
            self.stdout.write(f"  {item['icon']} {item['name_en']} ({item['name_fa']})")
            self.stdout.write(f"     Cost: ${item['cost']:,} | Approval: +{item['approval_bonus']}%")

        self.stdout.write(self.style.SUCCESS(f'\nTotal: {len(economic)} economic + {len(welfare)} welfare = {len(INFRASTRUCTURE_CATALOG)} items'))
