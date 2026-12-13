"""Seed database with a default world and premade countries."""
from django.core.management.base import BaseCommand
from game.models import World, Country
from game.premade import get_premade_countries


class Command(BaseCommand):
    help = 'Create a default world with premade countries'

    def add_arguments(self, parser):
        parser.add_argument('--era', type=str, default='modern', help='Era (modern, ww2, ww1, cold_war)')
        parser.add_argument('--name', type=str, default='Global Conflict', help='World name')

    def handle(self, *args, **options):
        era = options['era']
        name = options['name']

        world, created = World.objects.get_or_create(
            name=name,
            defaults={
                'era': era,
                'status': 'active',
                'description': f'A {era} era world for strategic warfare',
                'max_players': 20,
                'turn': 0,
                'speed': 1,
            }
        )

        if not created:
            self.stdout.write(self.style.WARNING(f'World "{name}" already exists (id={world.id})'))
        else:
            self.stdout.write(self.style.SUCCESS(f'Created world "{name}" (id={world.id}, era={era})'))

        premade = get_premade_countries(era)
        created_count = 0
        for pc in premade:
            _, was_created = Country.objects.get_or_create(
                world=world,
                name=pc['name'],
                defaults=pc,
            )
            if was_created:
                created_count += 1

        self.stdout.write(self.style.SUCCESS(
            f'Done! World: {world.name} (id={world.id}), Countries: {created_count} created, '
            f'{len(premade) - created_count} already existed'
        ))
