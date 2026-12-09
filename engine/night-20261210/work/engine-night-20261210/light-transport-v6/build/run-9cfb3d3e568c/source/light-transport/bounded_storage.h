#pragma once
// Clang is the supported Android/host compiler. No C++ runtime/CRT is needed.
#if !defined(__clang__)
#error This freestanding component requires Clang atomic builtins.
#endif
namespace rrp::night {
using u8=__UINT8_TYPE__;using u32=__UINT32_TYPE__;using u64=__UINT64_TYPE__;
using usize=__SIZE_TYPE__;
template<class T,usize N>struct Array{
 T values[N]{};
 constexpr T& operator[](usize n)noexcept{return values[n];}
 constexpr const T& operator[](usize n)const noexcept{return values[n];}
 static constexpr usize size()noexcept{return N;}
};
struct AtomicCursor{
 alignas(4) u32 value{};
 u32 relaxed()const noexcept{return __atomic_load_n(&value,__ATOMIC_RELAXED);}
 u32 acquire()const noexcept{return __atomic_load_n(&value,__ATOMIC_ACQUIRE);}
 void relaxed(u32 n)noexcept{__atomic_store_n(&value,n,__ATOMIC_RELAXED);}
 void release(u32 n)noexcept{__atomic_store_n(&value,n,__ATOMIC_RELEASE);}
};
static_assert(__atomic_always_lock_free(4,nullptr),"The queue requires lock-free uint32 cursors.");
template<class T,u32 Capacity>class SpscQueue{
 static_assert(Capacity>=2&&(Capacity&(Capacity-1))==0,"Power-of-two bounded queue");
 static_assert(__is_trivially_copyable(T),"Packets must be immutable value copies");
 alignas(64) AtomicCursor head_{};
 alignas(64) AtomicCursor tail_{};
 Array<T,Capacity> slots_{};
public:
 bool push(const T& packet)noexcept{
  const u32 head=head_.relaxed(),tail=tail_.acquire();
  if(u32(head-tail)>=Capacity)return false;
  slots_[head&(Capacity-1)]=packet;head_.release(head+1);return true;
 }
 bool pop(T& packet)noexcept{
  const u32 tail=tail_.relaxed(),head=head_.acquire();
  if(tail==head)return false;
  packet=slots_[tail&(Capacity-1)];tail_.release(tail+1);return true;
 }
 bool empty()const noexcept{return head_.acquire()==tail_.acquire();}
 static constexpr u32 capacity()noexcept{return Capacity;}
};
}
