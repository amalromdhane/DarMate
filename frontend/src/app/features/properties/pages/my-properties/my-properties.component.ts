// import { Component, inject, OnInit, signal } from '@angular/core';
// import { RouterLink } from '@angular/router';
// import { Page, PropertyCard } from '../../../../models';
// import { StatusLabelPipe } from '../../../../shared/pipes/status-label.pipe';
// import { PropertyCardComponent } from '../../components/property-card/property-card.component';
// import { PropertyService } from '../../services/property.service';
// @Component({ selector: 'app-my-properties', standalone: true, imports: [RouterLink, PropertyCardComponent, StatusLabelPipe], templateUrl: './my-properties.component.html', styleUrl: './my-properties.component.css' })
// export class MyPropertiesComponent implements OnInit {
//   private svc = inject(PropertyService);
//   data = signal<Page<PropertyCard> | null>(null);
//   ngOnInit(): void { this.load(); }
//   load(): void { this.svc.mine().subscribe(d => this.data.set(d)); }
//   toggle(p: PropertyCard): void { this.svc.setStatus(p.id, p.status === 'AVAILABLE' ? 'SUSPENDED' : 'AVAILABLE').subscribe(() => this.load()); }
//   remove(p: PropertyCard): void { if (confirm('Supprimer cette annonce ?')) this.svc.remove(p.id).subscribe(() => this.load()); }
// }

import { DecimalPipe } from '@angular/common';
import { Component, computed, inject, OnInit, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { ToastService } from '../../../../core/toast.service';
import { Img, Page, PropertyCard } from '../../../../models';
import { IconComponent } from '../../../../shared/components/icon/icon.component';
import { PaginationComponent } from '../../../../shared/components/pagination/pagination.component';
import { mediaUrls } from '../../../../shared/media-url';
import { StatusLabelPipe } from '../../../../shared/pipes/status-label.pipe';
import { PropertyService } from '../../services/property.service';
@Component({ selector: 'app-my-properties', standalone: true, imports: [RouterLink, IconComponent, PaginationComponent, StatusLabelPipe, DecimalPipe], templateUrl: './my-properties.component.html', styleUrl: './my-properties.component.css' })
export class MyPropertiesComponent implements OnInit {
  private svc = inject(PropertyService); private toast = inject(ToastService);
  data = signal<Page<PropertyCard> | null>(null); loading = signal(true); page = signal(1);
  filter = signal(''); busy = signal<number[]>([]); confirming = signal<number | null>(null); skeletons = [1, 2, 3];
  items = computed(() => this.data()?.items ?? []);
  counts = computed(() => { const m = new Map<string, number>(); for (const p of this.items()) m.set(p.status ?? '', (m.get(p.status ?? '') ?? 0) + 1); return [...m]; });
  visible = computed(() => this.items().filter(p => !this.filter() || p.status === this.filter()));
  online = computed(() => this.items().filter(p => p.status === 'AVAILABLE').length);
  paused = computed(() => this.items().filter(p => p.status === 'SUSPENDED').length);
  ngOnInit(): void { this.load(); }
  load(): void {
    this.svc.mine(this.page()).subscribe({
      next: d => { this.data.set(d); this.loading.set(false); },
      error: () => this.loading.set(false),
    });
  }
  go(p: number): void { this.page.set(p); this.filter.set(''); this.confirming.set(null); this.loading.set(true); this.load(); window.scrollTo({ top: 0, behavior: 'smooth' }); }
  cover(p: PropertyCard): string | null {
    const r = p as unknown as Record<string, unknown>;
    const first = mediaUrls(r['images'] as Img[] | undefined)[0];
    if (first) return first;
    const c = (r['cover_url'] ?? r['image_url'] ?? r['cover'] ?? r['main_image'] ?? r['thumbnail']) as string | undefined;
    return c ? mediaUrls([{ id: 0, url: c }])[0] ?? null : null;
  }
  private done(p: PropertyCard): void { this.busy.update(l => l.filter(id => id !== p.id)); }
  toggle(p: PropertyCard): void {
    const next = p.status === 'AVAILABLE' ? 'SUSPENDED' : 'AVAILABLE';
    this.busy.update(l => [...l, p.id]);
    this.svc.setStatus(p.id, next).subscribe({
      next: () => { this.done(p); this.toast.show(next === 'AVAILABLE' ? 'Annonce remise en ligne.' : 'Annonce suspendue.'); this.load(); },
      error: () => this.done(p),
    });
  }
  remove(p: PropertyCard): void {
    this.busy.update(l => [...l, p.id]);
    this.svc.remove(p.id).subscribe({
      next: () => {
        this.done(p); this.confirming.set(null); this.toast.show('Annonce supprimée.');
        if (this.items().length === 1 && this.page() > 1) this.page.update(n => n - 1);
        this.load();
      },
      error: () => this.done(p),
    });
  }
}