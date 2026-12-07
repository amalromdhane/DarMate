import { Routes } from '@angular/router';
export const RECEIPT_ROUTES: Routes = [
  { path: '', loadComponent: () => import('./pages/receipt-list/receipt-list.component').then(m => m.ReceiptListComponent) },
  { path: ':id', loadComponent: () => import('./pages/receipt-detail/receipt-detail.component').then(m => m.ReceiptDetailComponent) },
];
