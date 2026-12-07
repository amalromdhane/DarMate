import { DatePipe, DecimalPipe } from '@angular/common';
import { Component, inject, OnInit, signal } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { Receipt } from '../../../../models';
import { ReceiptService } from '../../services/receipt.service';
@Component({ selector: 'app-receipt-detail', standalone: true, imports: [RouterLink, DatePipe, DecimalPipe], templateUrl: './receipt-detail.component.html', styleUrl: './receipt-detail.component.css' })
export class ReceiptDetailComponent implements OnInit {
  private svc = inject(ReceiptService); private route = inject(ActivatedRoute);
  r = signal<Receipt | null>(null); notFound = signal(false);
  ngOnInit(): void { this.svc.get(Number(this.route.snapshot.paramMap.get('id'))).subscribe({ next: r => this.r.set(r), error: () => this.notFound.set(true) }); }
  print(): void { window.print(); }
  net(r: Receipt): number { return Number(r.amount) - Number(r.service_fee); }
}
