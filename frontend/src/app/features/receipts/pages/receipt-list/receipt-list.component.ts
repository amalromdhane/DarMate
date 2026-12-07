import { DatePipe, DecimalPipe } from '@angular/common';
import { Component, computed, inject, OnInit, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { AuthService } from '../../../../core/auth.service';
import { Receipt } from '../../../../models';
import { ReceiptService } from '../../services/receipt.service';
@Component({ selector: 'app-receipt-list', standalone: true, imports: [RouterLink, DatePipe, DecimalPipe], templateUrl: './receipt-list.component.html', styleUrl: './receipt-list.component.css' })
export class ReceiptListComponent implements OnInit {
  private svc = inject(ReceiptService); auth = inject(AuthService);
  box = signal<'paid' | 'received'>(this.auth.isOwner() && !this.auth.isSeeker() ? 'received' : 'paid');
  items = signal<Receipt[]>([]); loading = signal(true);
  both = computed(() => this.auth.isOwner() && this.auth.isSeeker());
  total = computed(() => this.items().reduce((t, r) => t + Number(r.amount), 0));
  ngOnInit(): void { this.load(); }
  setBox(b: 'paid' | 'received'): void { this.box.set(b); this.load(); }
  load(): void { this.loading.set(true); this.svc.list(this.box()).subscribe({ next: i => { this.items.set(i); this.loading.set(false); }, error: () => this.loading.set(false) }); }
}
